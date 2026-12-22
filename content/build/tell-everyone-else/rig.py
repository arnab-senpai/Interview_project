"""The news rig: one dinner with about 600 events between the order service and the kitchen, while programs crash.

Runs after kit.py, in the browser (Pyodide) and in the tests. A Messenger has save(order, state), relay() and
consume(lane). Three kinds of programs use it: the order service, the relay, and one kitchen reader for each lane.
Each of them can crash before or after any call to a database or to the stream, and is started again a second later.
"""
import random
import sys

DINNERS, SECONDS, ORDERS_PER_S = 3, 60, 8
STEP, WORK_S = 0.05, 0.15  # the clock of the rig, and the kitchen's time for one event
CRASH, FAIL = 0.004, 0.01
BUSY = [(20, 22), (45, 47)]  # in these seconds, the stream refuses every second event
PERSON_S = 120  # after so long, somebody on call removes an event that blocks a lane
DELAY_S = 10


class Crash(BaseException):
    """The program stops right here."""


class Watched:
    """A database, the stream or a transaction. Calls the hook before and after everything that is done with it."""

    def __init__(self, inner, hook):
        self.__dict__.update(_inner=inner, _hook=hook)

    def __getattr__(self, name):
        got = getattr(self._inner, name)
        if not callable(got):
            return got

        def do(*args, **kwargs):
            self._hook("before", name, args)
            result = got(*args, **kwargs)
            self._hook("after", name, args)
            return Watched(result, self._hook) if isinstance(result, Tx) else result

        return do


class Dinner:
    """One dinner, from the first order until all is quiet."""

    def __init__(self, messenger_class, seed):
        self.rng, self.now, self.lanes = random.Random(seed), 0.0, messenger_class.LANES
        self.shop, self.stream, self.kitchen = Shop(), Stream(self.lanes), Kitchen()
        self.app = messenger_class(*(Watched(x, self.hook) for x in (self.shop, self.stream, self.kitchen)))
        self.todo, self.saved, self.arrived = [], {}, {}
        for n in range(SECONDS * ORDERS_PER_S):
            at, order = n / ORDERS_PER_S, f"order {n + 1}" + (" broken" if n in (90, 260) else "")
            self.todo.append((at, order, "placed"))
            if self.rng.random() < 0.25:
                self.todo.append((at + self.rng.uniform(1, 5), order, "cancelled"))
        self.todo.sort()

    def hook(self, when, name, args):
        if name == "publish" and when == "before" and self.rng.random() < (0.5 if any(a <= self.now < b for a, b in BUSY) else FAIL):
            raise Failed("the stream is busy")
        if self.rng.random() < CRASH:
            raise Crash

    def turn(self, do, *args):
        """Runs one step of a program. Returns the seconds until its next one."""
        try:
            did = do(*args)
        except Crash:
            return 1.0
        except BadEvent:
            return 1.0
        except Failed:
            return 0.2
        return WORK_S if did else STEP

    def run(self):
        ready = {"shop": 0.0, "relay": 0.0, **{lane: 0.0 for lane in range(self.lanes)}}
        stuck, quiet = {}, 0
        while quiet < 40 and self.now < 600:
            self.now = round(self.now + STEP, 2)
            quiet += 1
            while self.todo and self.todo[0][0] <= self.now and ready["shop"] <= self.now:
                _, order, state = self.todo[0]
                if self.shop.orders.get(order) == state:  # it was saved, and the crash came after that
                    self.todo.pop(0)
                    continue
                if self.shop.orders.get(order) is None and state == "cancelled":
                    self.todo.pop(0)
                    continue
                wait = self.turn(self.app.save, order, state)
                if self.shop.orders.get(order) == state:
                    self.saved[order, state] = self.now
                    self.todo.pop(0)
                ready["shop"] = self.now + (wait if wait >= 0.2 else 0)
                quiet = 0
            if ready["relay"] <= self.now:
                ready["relay"] = self.now + max(0.2, self.turn(self.app.relay))
            if self.shop.outbox or self.todo:
                quiet = 0
            for lane in range(self.lanes):
                at = self.kitchen.position(lane)
                event = self.stream.read(lane, at)
                if event is None:
                    continue
                quiet = 0
                since = stuck.setdefault((lane, at), self.now)
                if self.now - since > PERSON_S:
                    self.kitchen.positions[lane] = at + 1
                    self.kitchen.parked.append(event)
                elif ready[lane] <= self.now:
                    ready[lane] = self.now + self.turn(self.app.consume, lane)
                    if self.kitchen.orders.get(event.order) == event.state:
                        self.arrived.setdefault((event.order, event.state), self.now)
        return self

    def results(self):
        fine = [o for o in self.shop.orders if "broken" not in o]
        told = {(e.order, e.state) for lane in self.stream.lanes for e in lane}
        untold = {o for (o, s) in self.saved if (o, s) not in told}
        missed = {o for o in fine if o not in self.kitchen.orders and o not in untold}
        twice = {o for o in fine if self.kitchen.cooked.get(o, 0) > 1}
        wrong = {o for o in fine if o in self.kitchen.orders and o not in untold and self.kitchen.orders[o] != self.shop.orders[o]}
        delays = sorted(at - self.saved[key] for key, at in self.arrived.items() if key in self.saved and "broken" not in key[0])
        return {"untold": untold, "missed": missed, "twice": twice, "wrong": wrong, "delays": delays or [0], "orders": list(self.shop.orders)}


def _seconds(value):
    return f"{value:.0f} s" if value >= 10 else f"{value:.1f} s"


def settings(messenger_class, choices):
    """The same code with other numbers of lanes, as the table in the decision step."""
    rows = []
    for (lanes,) in choices:
        r = Dinner(type("Tuned", (messenger_class,), {"LANES": int(lanes)}), 1).run().results()
        d = r["delays"]
        rows.append([f"LANES {lanes:g}", _seconds(d[len(d) // 2]), _seconds(d[-1]), str(len(r["wrong"]))])
    return {"head": ["Setting", "Usual delay", "Longest delay", "Orders in a wrong state"], "rows": rows,
            "note": f"Each lane has one reader, and it needs {1000 * WORK_S:.0f} ms for an event. At dinner time, about 10 events come in per second."}


def _running_line():
    """The line of the learner's code that made the current call. judge_harness.py names that code."""
    frame = sys._getframe()
    while frame and frame.f_code.co_filename != "<your code>":
        frame = frame.f_back
    return frame.f_lineno if frame else None


class Shown:
    """A few steps on a stage: Meera's order, with a crash at the worst moment."""

    def __init__(self, messenger_class, crash=None, slow=None):
        self.shop, self.stream, self.kitchen = Shop(), Stream(2), Kitchen()
        self.steps, self.crash, self.slow = [], crash, slow
        two = type(messenger_class.__name__, (messenger_class,), {"LANES": 2})
        self.app = two(*(Watched(x, self.hook) for x in (self.shop, self.stream, self.kitchen)))
        self.outbox = "add_event" in messenger_class.save.__code__.co_names
        self.running, self.before = True, ({}, {}, {})

    def committed(self):
        """What has changed with this commit, in words."""
        was, self.before = self.before, (dict(self.shop.orders), dict(self.kitchen.positions), dict(self.kitchen.cooked) | {"": dict(self.kitchen.orders)})
        now = self.before
        if now[0] != was[0]:
            return "The order is saved" + (", and its event with it" if self.outbox else "")
        moved, did = now[1] != was[1], now[2] != was[2] if was[2] else bool(self.kitchen.orders)
        if moved and did:
            return "In one step, the reader moves on and the kitchen does what the event says"
        if did:
            return "The kitchen does what the event says"
        return "The reader moves on to the next event" + (". The kitchen has seen this number before" if self.kitchen.done else "") if moved else "Nothing to do"

    def hook(self, when, name, args):
        if not self.running:
            return
        if self.crash and self.crash[:2] == (when, name):
            who, self.crash = self.crash[2], None
            self.show(f"{who} crashes in this moment", _running_line(), "bad")
            raise Crash
        says = {"commit": self.committed, "publish": lambda: f"The event goes into lane {args[1] + 1}: {args[0].order} {args[0].state}",
                "mark_sent": lambda: "The event is marked as sent"}
        if when == "after" and name in says:
            self.show(says[name](), _running_line())

    def show(self, say, line=None, state="hot"):
        lanes = [{"title": "Order service", "sub": "orders", "items": [{"lines": [o, s], "state": "plain"} for o, s in self.shop.orders.items()]}]
        if self.outbox:
            lanes.append({"title": "Outbox", "sub": "not sent yet", "items": [{"lines": [f"no. {e.number}", f"{e.order} {e.state}"], "state": "risk"} for e in self.shop.outbox]})
        for n, lane in enumerate(self.stream.lanes):
            lanes.append({"title": f"Lane {n + 1}", "sub": "of the stream", "items": [
                {"lines": [f"no. {e.number}", f"{e.order} {e.state}"], "state": "gone" if i < self.kitchen.position(n) else "plain"} for i, e in enumerate(lane)]})
        items = []
        for o, s in self.kitchen.orders.items():
            cooked, right = self.kitchen.cooked.get(o, 0), s == self.shop.orders.get(o)
            items.append({"lines": [f"{o} {s}", f"cooked {cooked}x"], "state": "wrong" if cooked > 1 or not right and state == "end" else "good" if state == "end" else "plain"})
        lanes.append({"title": "Kitchen", "sub": "what it knows", "items": items})
        self.steps.append({"say": say, "detail": "", "line": line, "clock": 0, "lanes": lanes})

    def do(self, *call):
        name, *args = call
        try:
            getattr(self.app, name)(*args)
        except (Crash, Failed):
            return False
        return True

    def read_all(self, lanes):
        for lane in lanes:
            for _ in range(6):
                if self.stream.read(lane, self.kitchen.position(lane)) is None:
                    break
                self.do("consume", lane)

    def play(self):
        self.do("save", "order 1", "placed")
        self.do("relay")
        if self.slow is not None:
            self.do("save", "order 1", "cancelled")
        self.do("relay")
        order = [1, 0] if self.slow else [0, 1]
        if self.slow is not None and len({n for n, lane in enumerate(self.stream.lanes) if lane}) > 1:
            first = next(n for n, lane in enumerate(self.stream.lanes) if lane and lane[0].state == "placed")
            order = [1 - first, first]
            self.show(f"The reader of lane {first + 1} is a bit slow today, and the other one is quicker")
        self.read_all(order)
        self.running = False
        want, got = self.shop.orders, self.kitchen.orders
        cooked = max(self.kitchen.cooked.values(), default=0)
        self.right = got == want and cooked < 2
        say = "The kitchen has never heard of order 1" if not got else "Order 1 was cooked twice" if cooked > 1 else \
            "Order 1 was cancelled, and the kitchen cooks it" if got != want else "Both sides agree"
        self.show(say, None, "end")
        return self


def replay(messenger_class):
    """The first of four small stories that goes wrong with this code. If all go well, the last one."""
    stories = [{"crash": ("before", "publish", "The order service") if "add_event" not in messenger_class.save.__code__.co_names else None},
               {"crash": ("before", "mark_sent", "The relay")}, {"crash": ("before", "apply", "The kitchen's reader")}, {"slow": True}]
    played = [Shown(messenger_class, **story).play() for story in stories]
    shown = next((p for p in played if not p.right), played[1])
    return {"steps": shown.steps, "key": [{"state": "risk", "text": "still to be sent"}, {"state": "gone", "text": "read by the kitchen"}, {"state": "wrong", "text": "not as it should be"}]}


def break_it(messenger_class, sprint=1):
    """Everything one press of "Run three dinners" shows."""
    results = [Dinner(messenger_class, seed).run().results() for seed in range(1, DINNERS + 1)]
    count = {k: sum(len(r[k]) for r in results) for k in ("untold", "missed", "twice", "wrong")}
    delay = max(r["delays"][-1] for r in results)
    ok = [count[k] == 0 for k in ("untold", "missed", "twice", "wrong")] + [delay <= DELAY_S]
    orders = sum(len(r["orders"]) for r in results)
    bad = [r["untold"] | r["missed"] | r["twice"] | r["wrong"] for r in results]
    cells = "".join("x" if o in b else "." for r, b in zip(results, bad) for o in r["orders"])
    n = cells.count("x")
    if n:
        title = f"The kitchen is wrong about {n} of {orders:,} orders"
    elif not ok[4]:
        title = f"The kitchen is right in the end, but {_seconds(delay)} late"
    else:
        title = f"{orders:,} orders, and the kitchen knows all of them"
    pick = next(((k, sorted(r[k])[0]) for k in ("untold", "missed", "twice", "wrong") for r in results if r[k]), None)
    texts = {"untold": "was saved, and nobody ever told the kitchen.", "missed": "was announced, but the kitchen never cooked it.",
             "twice": "was cooked twice.", "wrong": "was cancelled, and the kitchen still thinks that it should be cooked."}
    return {"done": all(ok[:sprint]) if sprint == 1 else all(ok[:3]) if sprint == 2 else all(ok), "ok": all(ok), "title": title,
            "text": "Each square is an order. For the red ones, the kitchen knows something else than the order service.",
            "grid": {"cells": cells, "label": f"{n} of {orders} orders went wrong"},
            "example": {"title": "One of them", "text": f"{pick[1].capitalize()} {texts[pick[0]]}"} if pick else None,
            "goals": {"title": "What the kitchen knows", "rows": [
                {"label": "Orders nobody told it about", "value": str(count["untold"]), "need": "none", "ok": ok[0]},
                {"label": "Orders it lost on the way", "value": str(count["missed"]), "need": "none", "ok": ok[1]},
                {"label": "Orders cooked twice", "value": str(count["twice"]), "need": "none", "ok": ok[2]},
                {"label": "Cancelled, but still cooked", "value": str(count["wrong"]), "need": "none", "ok": ok[3]},
                {"label": "Longest delay", "value": _seconds(delay), "need": f"at most {DELAY_S} s", "ok": ok[4]}],
                "note": f"{DINNERS} dinners with {SECONDS * ORDERS_PER_S} orders each. A program crashes about once in {1 / CRASH / 2:.0f} calls, and is back after a second. "
                        "Two events in each dinner are broken, and don't count."},
            "replay": replay(messenger_class)}
