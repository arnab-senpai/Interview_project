"""The overload rig: an order service with ten workers, and an app that asks again when it gets no answer.

Runs after kit.py, in the browser (Pyodide) and in the tests. Two evenings are played. In the first one, the service is
slow for ten seconds, and the question is how long it takes until all is well again. In the second one, there's a rush with
more requests than the service can do. Nothing after the ten slow seconds is scripted.
"""
import heapq
import random

WORKERS, WORK_S, PATIENCE = 10, 0.25, 2.0  # so 40 requests a second, and the app waits 2 s for an answer
NORMAL, RUSH, LOST = 30, 60, 0.01  # requests a second, and the share of calls that get lost in the network
SLOW = (20, 30)  # in these seconds, everything takes four times as long
RESTAURANTS = 40


class Evening:
    """Customers, the app, the line and the workers. An event queue decides who is next."""

    def __init__(self, traffic, seconds, rate, slow=(0, 0), seed=1, workers=WORKERS, work=WORK_S, times=4, lost=LOST, checkouts=0.25, places=RESTAURANTS):
        self.t, self.seconds, self.slow, self.workers, self.work, self.times, self.lost = traffic, seconds, slow, workers, work, times, lost
        self.rng, self.line, self.busy, self.n, self.events, self.ids = random.Random(seed), deque(), {}, 0, [], 0
        self.started, self.results, self.calls, self.spent, self.wasted = [], {}, [], 0, 0
        self.trying, self.last, self.places = {}, None, places
        at = 0.0
        while at < seconds:
            kind = "checkout" if self.rng.random() < checkouts else "menu"
            self.push(at, "new", (len(self.started), kind))
            self.started.append((at, kind))
            at += self.rng.expovariate(rate) if workers > 1 else 1 / rate

    def push(self, at, what, data):
        self.n += 1
        heapq.heappush(self.events, (at, self.n, what, data))

    def ask(self, now, customer, kind, tries):
        """The app sends one call."""
        self.calls.append(now)
        self.ids += 1
        about = f"order {customer}" if kind == "checkout" else f"restaurant {customer % self.places + 1}"
        request = Request(self.ids, kind, about, now + PATIENCE)
        self.trying[request.number] = (customer, kind, tries)
        if self.rng.random() < self.lost:
            self.push(now + 0.3, "failed", request)
            return
        self.last = "let_in"
        if self.t.let_in(request, self.line):
            self.line.append(request)
            self.push(request.deadline, "failed", request)
        else:
            self.push(now + 0.02, "failed", request)

    def free(self, now):
        """Every free worker takes a request."""
        while self.line and len(self.busy) < self.workers:
            self.last = "next_request"
            request = self.t.next_request(self.line, now)
            if request is None:
                break
            took = self.work * (self.times if self.slow[0] <= now < self.slow[1] else 1)
            self.busy[request.number] = request
            self.push(now + took, "done", (request, took))

    def step(self):
        now, _, what, data = heapq.heappop(self.events)
        if what == "new":
            customer, kind = data
            if hasattr(self.t, "new_request"):
                self.t.new_request()
            self.ask(now, customer, kind, 0)
        elif what == "again":
            self.ask(now, *data)
        elif what == "done":
            request, took = data
            del self.busy[request.number]
            self.spent += took
            waiting = self.trying.pop(request.number, None)
            if waiting is None:
                self.wasted += took
            else:
                self.results.setdefault(waiting[0], ("ok", now))
                if hasattr(self.t, "remember"):
                    self.t.remember(request, f"the menu of {request.about}")
        elif what == "failed" and data.number in self.trying:
            customer, kind, tries = self.trying.pop(data.number)
            tries += 1
            self.last = "may_retry"
            if self.t.may_retry(tries):
                self.push(now + max(0.0, self.t.wait_before(tries)), "again", (customer, kind, tries))
            else:
                kept = self.t.without_service(data) if hasattr(self.t, "without_service") else None
                self.results.setdefault(customer, ("kept" if kept is not None else "error", now))
        self.free(now)
        return now

    def run(self):
        while self.events and self.events[0][0] < self.seconds + 15:
            self.step()
        return self

    def share(self, kind, start, end, good=("ok",)):
        """How many of the customers who began in this time got an answer, in percent."""
        them = [n for n, (at, k) in enumerate(self.started) if start <= at < end and k in kind]
        return 100 * sum(self.results.get(n, ("error", 0))[0] in good for n in them) / max(1, len(them))

    def recovered(self, end):
        """Seconds after `end` until 95% are served again, for five seconds in a row. None: never."""
        for s in range(int(end), int(self.seconds) - 5):
            if all(self.share(("checkout", "menu"), s + k, s + k + 1) >= 95 for k in range(5)):
                return s - end
        return None

    def worst(self):
        """The most calls for each new request, over ten seconds."""
        most = 0
        for s in range(0, int(self.seconds) - 10, 5):
            new = sum(s <= at < s + 10 for at, _ in self.started)
            most = max(most, sum(s <= at < s + 10 for at in self.calls) / max(1, new))
        return most


def _evenings(traffic_class):
    slow = Evening(traffic_class(), 120, NORMAL, SLOW, seed=3).run()
    rush = Evening(traffic_class(), 60, RUSH, seed=4).run()
    return slow, rush


def _after(seconds, most=90):
    return "never" if seconds is None else f"{seconds:.0f} s"


def settings(traffic_class, choices):
    """The same code with other retry budgets, as the table in the decision step."""
    rows = []
    for (share,) in choices:
        tuned = type("Tuned", (traffic_class,), {"SHARE": share, "__init__": lambda self: (traffic_class.__init__(self), setattr(self, "tokens", min(10, share * 100)))[0]})
        slow, rush = _evenings(tuned)
        calm = Evening(tuned(), 120, NORMAL, seed=5).run()
        rows.append([f"SHARE {share:g}", f"{100 - calm.share(('checkout',), 0, 120):.1f}%", f"{slow.worst():.2f}", f"{rush.share(('checkout',), 0, 60):.1f}%"])
    return {"head": ["Setting", "Failed checkouts, quiet evening", "Calls per request, at worst", "Checkouts that worked in the rush"], "rows": rows,
            "note": f"One call in {1 / LOST:.0f} gets lost in the network. On a quiet evening, a retry is all it takes."}


def replay(traffic_class):
    """One worker, a slow start, and what happens to the line after it."""
    limits = {k: max(1, v // 8) for k, v in getattr(traffic_class, "LIMITS", {}).items()}
    t = type("Small", (traffic_class,), {"LIMIT": 3, "LIMITS": limits})()
    t.tokens = 2
    if hasattr(t, "remember"):
        t.remember(Request(0, "menu", "restaurant 1", 0), "the menu of restaurant 1")
    e = Evening(t, 7, 1.25, (0, 3), workers=1, work=0.5, times=6, lost=0, checkouts=0.5, seed=2, places=1)
    steps, at = [], 0.4

    def line_of(name):
        f = getattr(traffic_class, name or "", None)
        return f.__code__.co_firstlineno if f else None

    def card(request, state=None):
        left = request.number not in e.trying
        return {"lines": [f"no. {request.number}", request.kind], "state": state or ("risk" if left else "plain")}

    while at < 9.5:
        while e.events and e.events[0][0] <= at:
            e.step()
        left = sum(r.number not in e.trying for r in e.line)
        working = list(e.busy.values())
        good, kept, bad = (sum(r[0] == what for r in e.results.values()) for what in ("ok", "kept", "error"))
        for_nobody = any(r.number not in e.trying for r in working)
        say = "The service is slow. One request takes 3 seconds" if at < 3 else "The service is as fast as before"
        if for_nobody:
            say += ". The worker does a request, but nobody waits for the answer any more"
        elif left:
            say += f". In the line, {left} of {len(e.line)} customers have already left"
        elif at >= 3 and not e.line:
            say += ", and the line is empty"
        lanes = [{"title": "Line", "sub": "waiting", "items": [card(r) for r in e.line][:8]},
                 {"title": "Worker", "sub": "does one at a time", "items": [card(r, "wrong" if r.number not in e.trying else "hot") for r in working]},
                 {"title": "Customers", "sub": "so far", "items": [{"lines": [str(n), text], "state": state} for n, text, state in
                                                                  ((good, "got an answer", "good"), (kept, "saw a kept menu", "good"), (bad, "saw an error", "wrong")) if n]},
                 {"title": "Calls", "sub": "sent by the app", "items": [{"lines": [str(len(e.calls))], "state": "plain"}]}]
        steps.append({"say": say, "detail": "", "line": line_of(e.last), "clock": round(at * 1000), "lanes": lanes})
        if not e.events and not e.busy:
            break
        at += 0.7
    return {"steps": steps, "key": [{"state": "risk", "text": "the customer has left"}, {"state": "wrong", "text": "work for nobody"}]}


def break_it(traffic_class, sprint=1):
    """Everything one press of "Run two evenings" shows."""
    slow, rush = _evenings(traffic_class)
    back, worst = slow.recovered(SLOW[1]), slow.worst()
    wasted = 100 * (slow.wasted + rush.wasted) / (slow.spent + rush.spent)
    pay, menus = rush.share(("checkout",), 0, 60), rush.share(("menu",), 0, 60, ("ok", "kept"))
    ok = [worst <= 1.5, back is not None and back <= 5, wasted <= 10, pay >= 99, menus >= 99]
    cells = "".join("." if slow.share(("checkout", "menu"), s, s + 1, ("ok", "kept")) >= 95 else "x" for s in range(110))
    if not ok[0]:
        title = f"The app sends {worst:.1f} calls for each request" + (", and the service never recovers" if back is None else "")
    elif not ok[1]:
        title = "The service never recovers" if back is None else f"Ten slow seconds, and then {back} s of errors"
    elif not ok[2]:
        title = f"{wasted:.0f}% of the work is for customers who have left"
    elif not ok[3]:
        title = f"In the rush, {100 - pay:.0f}% of the checkouts fail"
    elif not ok[4]:
        title = f"In the rush, {100 - menus:.0f}% of the menus don't open"
    else:
        title = "Ten slow seconds and a rush, and nobody has to call you"
    return {"done": {1: ok[0], 2: all(ok[:3])}.get(sprint, all(ok)), "ok": all(ok), "title": title,
            "text": f"Each square is a second of the first evening. In a red one, more than 5% of the customers got an error. The service is slow from second {SLOW[0]} to {SLOW[1]} only.",
            "grid": {"cells": cells, "label": f"{cells.count('x')} of {len(cells)} seconds with errors"},
            "example": None,
            "goals": {"title": "How the service copes", "rows": [
                {"label": "Calls for each request, at worst", "value": f"{worst:.1f}", "need": "1.5 or less", "ok": ok[0]},
                {"label": "Back to normal after the slow seconds", "value": _after(back), "need": "within 5 s", "ok": ok[1]},
                {"label": "Work for customers who have left", "value": f"{wasted:.0f}%", "need": "10% or less", "ok": ok[2]},
                {"label": "Checkouts that worked in the rush", "value": f"{pay:.1f}%", "need": "99% or more", "ok": ok[3]},
                {"label": "Menus that opened in the rush", "value": f"{menus:.1f}%", "need": "99% or more", "ok": ok[4]}],
                "note": f"The service can do {WORKERS / WORK_S:.0f} requests per second. On the first evening, {NORMAL} arrive, and for ten seconds each one takes four times as long. "
                        f"In the rush of the second evening, {RUSH} arrive, and a quarter of them are checkouts."},
            "replay": replay(traffic_class)}
