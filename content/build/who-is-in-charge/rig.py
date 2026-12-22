"""The payout rig: 300 nights with three workers. In each night, something goes wrong once.

Runs after kit.py, in the browser (Pyodide) and in the tests. A Worker has stand, hear, renew, in_charge, start and pay
(see the starter code). The rig is the outside world: every half second it gives each worker a turn.
"""
import random

NIGHTS, RIDERS = 300, 24
SILENCE = 3  # seconds without a sign of life before a worker stands for leader
GAP_S = 10
KINDS = ["the leader dies", "a follower is cut off", "the leader is cut off", "the leader freezes"]


class Host:
    """One machine with its worker on it."""

    def __init__(self, night, name):
        self.night, self.name = night, name
        self.dead, self.cut, self.asleep = False, False, 0
        self.heard, self.wait = 0.0, night.rng.uniform(0, 2)
        self.todo, self.pending, self.led = None, None, None

    def up(self):
        return not self.dead and self.night.now >= self.asleep


class Night:
    """One night. `fault` is one of KINDS; `freeze` is how long a frozen leader sleeps."""

    def __init__(self, worker_class, seed, fault, riders=RIDERS, freeze=None, trace=None, hiccups=0, length=60, pace=0.5):
        self.rng, self.now, self.trace = random.Random(seed), 0.0, trace
        self.pace = pace  # seconds for one payment
        self.fault, self.book, self.length = fault, Book([f"rider {n}" for n in range(1, riders + 1)]), length
        self.hosts = [Host(self, n) for n in "ABC"]
        for h in self.hosts:
            h.worker = worker_class(h.name, [])
        for h in self.hosts:
            h.worker.others = [Link(o.worker, lambda h=h, o=o: self.reach(h, o)) for o in self.hosts if o is not h]
        self.at = self.rng.uniform(6, 12) if trace is None else 6
        self.freeze = freeze or self.rng.uniform(4, 20)
        self.hiccups = [self.rng.uniform(5, length - 5) for _ in range(hiccups)]
        self.gap, self.last_led, self.changes, self.struck = 0.0, 0.0, 0, None

    def reach(self, a, b):
        return a.up() and b.up() and not a.cut and not b.cut

    def tell(self, say, method, host=None, state="hot"):
        if self.trace:
            self.trace(self, say, method, host, state)

    def strike(self):
        """The fault of this night. It hits the worker that is paying right now."""
        leader = next((h for h in self.hosts if h.todo is not None and h.worker.in_charge(self.now)), None)
        if not leader:
            return
        self.struck = leader
        if self.fault == KINDS[0]:
            leader.dead = True
            self.tell(f"Machine {leader.name} dies", None, leader, "gone")
        elif self.fault == KINDS[1]:
            self.struck = next(h for h in self.hosts if h is not leader)
            self.struck.cut = True
            self.tell(f"The network cable of {self.struck.name} is loose. Nobody can reach it, and it reaches nobody", None, self.struck, "risk")
        elif self.fault == KINDS[2]:
            leader.cut = True
            self.tell(f"The network cable of {leader.name} is loose. It can still reach the payout book", None, leader, "risk")
        else:
            leader.pending = leader.todo.pop(0) if leader.todo else None  # it has just checked, and is about to pay
            leader.asleep = self.now + self.freeze
            self.tell(f"{leader.name} is about to pay {leader.pending}, and freezes in that moment", "pay", leader, "gone")

    def ping(self, h):
        """The leader's sign of life to the others."""
        for o in self.hosts:
            if o is not h and self.reach(h, o):
                o.worker.hear(h.worker.leading, self.now)
                o.heard = self.now

    def turn(self, h):
        w, now = h.worker, self.now
        if w.leading is not None and now % 1 == 0:
            w.renew(now)
            if w.in_charge(now):
                self.ping(h)
        if w.in_charge(now):
            if h.led != w.leading or h.todo is None:
                h.led = w.leading
                try:
                    h.todo = w.start(self.book)
                except Refused:
                    w.leading, h.todo = None, None
                    return
                return
            if h.todo and now % self.pace == 0:
                rider = h.todo.pop(0)
                self.pay(h, rider, f"{h.name} pays {rider}")
            return
        if h.todo is not None:
            h.todo, h.led, h.heard = None, None, now
            self.tell(f"{h.name} isn't in charge any more, and stops", "in_charge", h, "plain")
        if now - h.heard > SILENCE + h.wait:
            h.wait = self.rng.uniform(0, 2)
            h.heard = now - SILENCE
            w.stand(now)
            if w.leading is not None and w.in_charge(now):
                self.changes += 1
                h.led = None
                self.tell(f"{h.name} hears nothing from a leader. It becomes the leader" + (f" with number {w.leading}" if hasattr(w, "number") else ""), "stand", h)
                self.ping(h)

    def pay(self, h, rider, say):
        before = len(self.book.payments)
        h.worker.pay(self.book, rider)
        paid = len(self.book.payments) > before
        twice = sum(p[0] == rider for p in self.book.payments) > 1
        if not paid:
            self.tell(f"{say}. The book refuses, because {h.name}'s number is too old", "pay", h, "good")
        else:
            self.tell(say + (". That's the second time" if twice else ""), "pay", h, "wrong" if twice else "hot")

    def run(self):
        while self.now < self.length:
            self.now += 0.5
            if self.trace and self.twice():
                break
            if self.struck is None and self.fault and self.now >= self.at:
                self.strike()
            for at in [t for t in self.hiccups if t <= self.now]:
                self.hiccups.remove(at)
                leader = next((h for h in self.hosts if h.up() and h.worker.in_charge(self.now)), None)
                if leader:
                    leader.asleep = self.now + self.rng.uniform(1, 6)
            for h in self.hosts:
                if h.pending and h.up():  # it wakes up in the middle of a payment, and doesn't know that time has passed
                    rider, h.pending = h.pending, None
                    self.pay(h, rider, f"{h.name} wakes up and goes on where it was: it pays {rider}")
            order = list(self.hosts)
            self.rng.shuffle(order)
            for h in order:
                if h.up():
                    self.turn(h)
            if any(h.up() and not h.cut and h.worker.in_charge(self.now) for h in self.hosts):
                self.last_led = self.now
            else:
                self.gap = max(self.gap, self.now - self.last_led)
        return self

    def twice(self):
        riders = [p[0] for p in self.book.payments]
        return sorted({r for r in riders if riders.count(r) > 1}, key=lambda r: int(r.split()[1]))

    def unpaid(self):
        return len(set(self.book.riders) - {p[0] for p in self.book.payments})


def settings(worker_class, choices):
    """The same workers with other leases, as the table in the decision step."""
    rows = []
    for (lease,) in choices:
        tuned = type("Tuned", (worker_class,), {"LEASE": int(lease)})
        gaps = [Night(tuned, s, KINDS[0], length=70).run().gap for s in range(40)]
        changes = [Night(tuned, s, None, riders=1, hiccups=6, length=120).run().changes - 1 for s in range(40)]
        rows.append([f"LEASE {lease:g} s", f"{max(gaps):.0f} s", f"{sum(changes) / len(changes):.1f} of 6"])
    return {"head": ["Setting", "Nobody in charge after a crash, at most", "Short pauses that cost the leader its job"], "rows": rows,
            "note": "The second column is from 40 nights in which the leader dies. In the third one, the leader is alive, but it stops for 1 to 6 seconds, 6 times in 2 minutes."}


def replay(worker_class):
    """One short night, with a fault that this code can't handle yet. If it handles all, the frozen leader."""
    kind = next((k for k in KINDS if any(Night(worker_class, s, k).run().twice() for s in range(12))), KINDS[3])
    steps = []

    def line(name):
        f = getattr(worker_class, name, None) if name else None
        return f.__code__.co_firstlineno if f else None

    def trace(night, say, method, host, state):
        lanes = []
        for h in night.hosts:
            w = h.worker
            sub = "dead" if h.dead else "frozen" if not h.up() else "can't be reached" if h.cut else ""
            lead = w.leading is not None and (w.in_charge(night.now) or not h.up())
            items = [{"lines": ["leader" + (f", number {w.leading}" if hasattr(w, "number") else "")], "state": state if h is host else "plain" if h.up() else "gone"}] if lead else []
            if not items and h is host:
                items = [{"lines": ["not in charge"], "state": state}]
            lanes.append({"title": f"Worker {h.name}", "sub": sub, "items": items})
        riders = [p[0] for p in night.book.payments]
        lanes.append({"title": "Payout book", "sub": f"has seen number {night.book.number}" if night.book.number else "",
                      "items": [{"lines": [r, f"by {who}"], "state": "wrong" if r in riders[:i] else "plain"} for i, (r, who, _) in enumerate(night.book.payments)]})
        steps.append({"say": say, "detail": "", "line": line(method), "clock": round(night.now * 1000), "lanes": lanes})

    seeds = range(200)
    small = {"riders": 8, "length": 30, "freeze": 10, "pace": 1}
    seed = next((s for s in seeds if (lambda n: n.struck and (n.twice() or kind == KINDS[3]))(Night(worker_class, s, kind, trace=lambda *a: None, **small).run())), 0)
    night = Night(worker_class, seed, kind, trace=trace, **small).run()
    twice = night.twice()
    trace(night, f"{twice[0].capitalize()} was paid twice" if twice else "Every rider was paid once", None, None, "plain")
    return {"steps": steps, "key": [{"state": "hot", "text": "what just happened"}, {"state": "wrong", "text": "paid twice"},
                                    *([{"state": "good", "text": "refused, as it should be"}] if any(i["state"] == "good" for s in steps for l in s["lanes"] for i in l["items"]) else [])]}


def break_it(worker_class, sprint=1):
    """Everything one press of "Run 300 nights" shows."""
    nights = [Night(worker_class, 1000 + n, KINDS[n * len(KINDS) // NIGHTS]).run() for n in range(NIGHTS)]
    twice = {k: sum(len(n.twice()) for n in nights if n.fault == k) for k in KINDS}
    unpaid, gap = sum(n.unpaid() for n in nights), max(n.gap for n in nights if n.fault == KINDS[0])
    ok = [twice[k] == 0 for k in KINDS] + [unpaid == 0 and gap <= GAP_S]
    cells = "".join("x" if n.twice() or n.unpaid() else "." for n in nights)
    bad = cells.count("x")
    done = {1: ok[0] and ok[1] and ok[4], 2: ok[0] and ok[1] and ok[2] and ok[4]}.get(sprint, all(ok))
    if unpaid:
        title = f"{unpaid:,} riders were not paid"
    elif bad:
        title = f"Riders were paid twice in {bad} of {NIGHTS} nights"
    elif not ok[4]:
        title = f"Nobody was in charge for {gap:.0f} seconds"
    else:
        title = f"{NIGHTS} nights, and every rider was paid exactly once"
    ex = next((n for n in nights if n.twice()), None)
    text = None
    if ex:
        rider = ex.twice()[0]
        who = [p[1] for p in ex.book.payments if p[0] == rider]
        text = f"In this night, {ex.fault}. {rider.capitalize()} was paid by worker {who[0]} and " + (f"by worker {who[1]}." if who[0] != who[1] else "then by the same worker again.")
    return {"done": done, "ok": all(ok), "title": title,
            "text": "Each square is a night. Red ones have a rider who was paid twice, or not at all.",
            "grid": {"cells": cells, "label": f"{bad} of {NIGHTS} nights went wrong"},
            "example": {"title": "One of them", "text": text} if text else None,
            "goals": {"title": "Riders paid twice, when...", "rows": [
                *({"label": k, "value": f"{twice[k]:,}", "need": "none", "ok": ok[i]} for i, k in enumerate(KINDS)),
                {"label": "Longest time without a leader", "value": f"{gap:.0f} s" if not unpaid else f"{unpaid:,} not paid", "need": f"at most {GAP_S} s", "ok": ok[4]}],
                "note": f"{NIGHTS // len(KINDS)} nights of each kind, with {RIDERS} riders. A frozen leader sleeps for 4 to 20 seconds. All workers can always reach the payout book."},
            "replay": replay(worker_class)}
