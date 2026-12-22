"""The game day rig: eight minutes of dinner peak, while one part after the other breaks, and in the end three at once.

Runs after kit.py, in the browser (Pyodide) and in the tests. A Dinner has place(order), tick() and alarm(). Orders are
played one after the other. Each takes the next free worker, and its waiting times keep that worker busy. So if a part
hangs, the workers run out, and that isn't scripted.
"""
import random

SECONDS, ORDERS_PER_S, WORKERS, PATIENCE = 480, 8, 20, 5
FOUND_S = 10
# (from, to, part, what happens)
FAULTS = [(60, 120, "tips", "hangs"), (150, 210, "payment", "flaky"), (240, 300, "orders", "down"), (330, 360, "kitchen", "down"),
          (390, 450, "tips", "hangs"), (390, 450, "payment", "flaky"), (390, 450, "kitchen", "half")]
USUAL = {"menu": (0.01, 0.03), "payment": (0.1, 0.6), "orders": (0.02, 0.05), "kitchen": (0.02, 0.05), "tips": (0.02, 0.06)}


class Real(Parts):
    """The five parts on a bad evening."""

    def __init__(self, seed=1, faults=FAULTS):
        super().__init__()
        self.rng, self.faults = random.Random(seed), faults

    def behaves(self, part):
        takes = self.rng.uniform(*USUAL[part])
        kind = next((k for a, b, p, k in self.faults if p == part and a <= self.now < b), None)
        if kind == "hangs":
            return 30, True, True
        if kind == "down":
            return 0.01, False, False
        if kind == "half" and self.rng.random() < 0.5:
            return 0.01, False, False
        if kind == "flaky" and self.rng.random() < 0.15:
            return takes, False, self.rng.random() < 0.5  # the money is taken, and the answer gets lost
        if self.rng.random() < 0.001:
            return takes, False, False
        return takes, True, True


class Evening:
    """Orders, workers, and somebody who reads the alarm every second."""

    def __init__(self, dinner_class, faults=FAULTS, seconds=SECONDS, seed=1):
        self.parts, self.rng, self.seconds, self.faults = Real(seed, faults), random.Random(seed), seconds, faults
        self.app = dinner_class(self.parts)
        self.free, self.log, self.alarms = [0.0] * WORKERS, [], {}  # log: (time, number, how it ended, how long it took)

    def run(self):
        number, crashed = 0, None
        for second in range(self.seconds + 30):
            self.parts.now = float(second)
            for part in self.app.alarm() or []:
                self.alarms.setdefault(part, []).append(second)
            self.app.tick()
            if second >= self.seconds:
                continue
            for i in range(ORDERS_PER_S):
                number += 1
                at = second + i / ORDERS_PER_S
                worker = self.free.index(min(self.free))
                start = max(at, self.free[worker])
                if start - at > PATIENCE:
                    self.log.append((at, number, "left", PATIENCE))
                    continue
                self.parts.now = start
                try:
                    self.app.place(Order(number, f"customer {self.rng.randrange(900)}", 300))
                    end = "ok"
                except Failed:
                    end = "error"
                self.free[worker] = self.parts.now
                self.log.append((at, number, end, self.parts.now - at))
        return self

    def results(self):
        good = {n for _, n, end, _ in self.log if end == "ok"}
        paid = self.parts.paid
        found = [f for f in self.faults if any(f[0] <= s <= f[0] + FOUND_S for s in self.alarms.get(f[2], []))]
        # an alarm may stay on for a while after a fault is over
        false = [(p, s) for p, seconds in self.alarms.items() for s in seconds if not any(a <= s <= b + 45 for a, b, q, _ in self.faults if q == p)]
        return {"found": found, "false": false, "bad": [x for x in self.log if x[2] != "ok"],
                "slow": [x for x in self.log if x[3] > 1.5],
                "money": sorted({n for n, times in paid.items() if times > 1} | {n for n in paid if n not in good}),
                "missing": sorted(n for n in good if any(n not in known for known in self.parts.has.values()))}


def settings(dinner_class, choices):
    """The same code with other time limits, as the table in the decision step."""
    rows = []
    for (wait,) in choices:
        e = Evening(type("Tuned", (dinner_class,), {"WAIT": wait})).run()
        r, total = e.results(), len(e.log)
        rows.append([f"WAIT {wait:g} s", f"{100 * len(r['bad']) / total:.1f}%", f"{100 * len(r['slow']) / total:.1f}%", str(len({p for p, _ in r["false"]}))])
    return {"head": ["Setting", "Orders that failed", "Orders slower than 1.5 s", "Healthy parts with an alarm"], "rows": rows,
            "note": "The same evening each time. A payment usually takes between 0.1 and 0.6 seconds."}


NAMES = {"tips": "The tips hang", "payment": "Payments are flaky", "orders": "The database is down", "kitchen": "The kitchen's tablet is offline"}


def replay(dinner_class):
    """The evening in steps of 30 seconds."""
    e = Evening(dinner_class).run()
    steps = []

    def line_of(name):
        f = getattr(dinner_class, name, None)
        return f.__code__.co_firstlineno if f else None

    for start in range(30, SECONDS, 30):
        end = start + 30
        mine = [x for x in e.log if start <= x[0] < end]
        broken = [p for a, b, p, _ in FAULTS if a <= start < b]
        ok = sum(x[2] == "ok" for x in mine)
        alarms = {p for p, seconds in e.alarms.items() if any(start <= s < end for s in seconds)}
        left = sum(x[2] == "left" for x in mine)
        if not broken:
            say = "All parts work" + (f", but {len(mine) - ok} of {len(mine)} orders still fail" if ok < 0.9 * len(mine) else
                                     " again. The alarm goes quiet after a few seconds" if alarms else "")
        else:
            say = ". ".join(NAMES[p] for p in broken) if len(broken) < 3 else "Three parts are broken at the same time"
            say += f". {ok} of {len(mine)} orders work"
        minute, second = divmod(start, 60)
        cards = [{"lines": [p, "broken" if p in broken else "fine"], "state": "wrong" if p in broken else "good"} for p in USUAL]
        out = [{"lines": [str(ok), "worked"], "state": "good"}]
        if len(mine) - ok - left:
            out.append({"lines": [str(len(mine) - ok - left), "saw an error"], "state": "wrong"})
        if left:
            out.append({"lines": [str(left), "waited and left"], "state": "wrong"})
        steps.append({"say": f"8:{minute:02d}:{second:02d} pm. {say}", "detail": "", "line": line_of("alarm" if alarms else "place"), "clock": 0, "lanes": [
            {"title": "Parts", "items": cards}, {"title": "Orders", "sub": "in 30 seconds", "items": out},
            {"title": "Alarm", "sub": "what it says", "items": [{"lines": [p], "state": "hot"} for p in USUAL if p in alarms]}]})
    return {"steps": steps, "key": [{"state": "good", "text": "fine"}, {"state": "wrong", "text": "broken, or an order that failed"}, {"state": "hot", "text": "named by the alarm"}]}


def break_it(dinner_class, sprint=1):
    """Everything one press of "Run the dinner peak" shows."""
    e = Evening(dinner_class).run()
    r, total = e.results(), len(e.log)
    failed, slow = 100 * len(r["bad"]) / total, 100 * len(r["slow"]) / total
    ok = [len(r["found"]) == len(FAULTS) and not r["false"], slow <= 1, failed <= 1, not r["money"], not r["missing"]]
    cells = "".join("x" if sum(x[2] != "ok" for x in e.log if s <= x[0] < s + 4) > 1 else "." for s in range(0, SECONDS, 4))
    if not ok[0]:
        title = f"The alarm named {len(r['found'])} of {len(FAULTS)} faults in time" if not r["false"] else "The alarm named a part that was fine"
    elif not ok[1]:
        title = f"{slow:.0f}% of the orders took far too long"
    elif not ok[2]:
        title = f"{failed:.0f}% of the orders failed"
    elif not ok[3]:
        title = f"{len(r['money'])} customers paid twice, or paid for nothing"
    elif not ok[4]:
        title = f"{len(r['missing'])} paid orders never arrived"
    else:
        title = "Seven faults in one evening, and dinner was served"
    text = None
    if r["money"]:
        n = r["money"][0]
        text = f"For order {n}, the money was taken {e.parts.paid[n]} times." if e.parts.paid[n] > 1 else f"The customer of order {n} has paid, and saw an error."
    elif r["missing"]:
        text = f"Order {r['missing'][0]} was confirmed, and the kitchen or the database doesn't know it."
    return {"done": {1: ok[0], 2: ok[0] and ok[1]}.get(sprint, all(ok)), "ok": all(ok), "title": title,
            "text": "Each square stands for four seconds of the evening. In a red one, orders failed.",
            "grid": {"cells": cells, "label": f"{cells.count('x')} of {len(cells)} moments with failed orders"},
            "example": {"title": "One of them", "text": text} if text else None,
            "goals": {"title": "How the evening went", "rows": [
                {"label": f"Faults named within {FOUND_S} s", "value": f"{len(r['found'])} of {len(FAULTS)}", "need": "all", "ok": ok[0]},
                {"label": "Orders slower than 1.5 s", "value": f"{slow:.1f}%", "need": "1% or less", "ok": ok[1]},
                {"label": "Orders that failed", "value": f"{failed:.1f}%", "need": "1% or less", "ok": ok[2]},
                {"label": "Paid twice, or paid for nothing", "value": str(len(r["money"])), "need": "none", "ok": ok[3]},
                {"label": "Confirmed orders that got lost", "value": str(len(r["missing"])), "need": "none", "ok": ok[4]}],
                "note": f"{SECONDS // 60} minutes with {total:,} orders and {WORKERS} workers. Minute 1: the tips hang. Minute 2: 15% of the payments fail, and half of those have "
                        "taken the money. Minute 4: the database is down. Minute 5: the kitchen is offline. Minute 6: tips, payment and kitchen together."},
            "replay": replay(dinner_class)}
