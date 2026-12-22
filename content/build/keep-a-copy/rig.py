"""The dinner rig: runs a learner's Orders on three machines through 1,000 dinners, and takes the leader away in each.

In the first 500 the leader dies. In the other 500 it only freezes: another machine takes over, and then the old
leader wakes up and carries on as if nothing had happened. Runs after kit.py, in the browser and in the tests.

An Orders takes (me, others). save(order) says whether the order is confirmed. From sprint 1, copy() runs on every
machine that believes it leads, and lead() runs on the one that has to take over. If lead() returns False, the rig
waits a second and asks again.
"""
import random
import sys

DIES = WAKES = 500
NOTICE_MS = 3000  # how long the other machines wait before they believe that the leader is gone
BACK_MS, SAVE_MS = 5000, 5
WRITE_MS = 0.25   # our own disk
NAMES = ["Meera", "Ravi", "Dev", "Sana", "Arun", "Kiran", "Divya", "Farhan"]


def _s(ms):
    return f"{ms / 1000:.0f} s" if ms >= 1000 else f"{ms:.1f} ms".replace(".0 ", " ")


class Dinner:
    """Three machines: A and B in Mumbai, C in Hyderabad. A leads."""

    def __init__(self, store_class, machine_class=Machine):
        self.clock = [0.0]
        self.machines = [machine_class(n) for n in "ABC"]
        self.stores = []
        for m in self.machines:
            others = [Link(o, 12.0 if "C" in (m.name, o.name) else 1.0, self.clock) for o in self.machines if o is not m]
            self.stores.append(store_class(m, sorted(others, key=lambda link: link._ms)))
        self.count, self.confirmed = 0, []
        self.asked = self.refused = 0
        self.spent = 0.0

    def order(self, at):
        """One customer orders at this machine. Returns the order, and whether the customer was told that it's in."""
        self.count += 1
        order = (self.count, NAMES[self.count % len(NAMES)])
        before = self.clock[0]
        told = self.stores[at].save(order) is not False
        self.spent += self.clock[0] - before + WRITE_MS
        self.asked += 1
        self.refused += not told
        if told:
            self.confirmed.append(order)
        return order, told

    def copy(self, at):
        copy = getattr(self.stores[at], "copy", None)
        if copy:
            copy()

    def take_over(self, at):
        lead = getattr(self.stores[at], "lead", None)
        return bool(lead) and lead() is not False


def _dinner(store_class, seed, wakes):
    """One dinner. Returns the Dinner, how long nobody led, and the confirmed orders that are missing at the end."""
    rng, d = random.Random(seed), Dinner(store_class)
    a, b, c = d.machines
    slow = rng.choice([None, b, c]) if rng.random() < 0.5 else None  # one of the others is away for a while
    away = rng.randrange(1, 10)
    for n in range(1, rng.randrange(14, 26)):
        if slow and n == away:
            slow.up = False
        if slow and n == away + 6:
            slow.up = True
        d.order(0)
        if n % 4 == 0:
            d.copy(0)
    saved = {"ms": d.spent / d.asked}
    a.up = False
    if rng.random() < 0.4:  # bad luck: one of the others is out of reach at the same moment
        b.up = c.up = True
        rng.choice([b, c]).up = False
    alive = [i for i in (1, 2) if d.machines[i].up]
    new, waited, before = rng.choice(alive), NOTICE_MS, d.clock[0]
    while not d.take_over(new):
        if waited > 9000 or not hasattr(d.stores[new], "lead"):
            return d, None, list(d.confirmed), saved
        waited += 1000
        b.up = c.up = True  # the third machine is back
    waited += d.clock[0] - before
    b.up = c.up = True
    if wakes and rng.random() < 0.3:  # the old leader wakes up before the new one has sent anything
        a.up = True
        d.order(0)
    d.copy(new)
    for n in range(3):
        d.order(new)
    if wakes:
        a.up = True  # it was only frozen, and some customers are still connected to it
        for n in range(3):
            d.order(0)
            d.order(new)
        d.copy(0)
        d.copy(new)
        d.order(0)
    d.copy(new)
    have = set(d.machines[new].read())
    lost = [o for o in d.confirmed if o not in have]
    if wakes and len({tuple(m.read()) for m in d.machines}) > 1:
        saved["differ"] = True
    return d, waited, lost, saved


def dinners(store_class):
    """All 1,000, as one table of results."""
    cells, down, lost, example, differ, ms = [], [], [0, 0], [None, None], 0, 0.0
    for n in range(DIES + WAKES):
        wakes = n >= DIES
        d, waited, gone, info = _dinner(store_class, n, wakes)
        cells.append("x" if gone or waited is None or info.get("differ") else ".")
        differ += bool(info.get("differ"))
        down.append(waited)
        lost[wakes] += len(gone)
        ms += info["ms"]
        if gone and not example[wakes]:
            example[wakes] = (n + 1, d, gone, waited)
    return {"cells": "".join(cells), "down": down, "lost": lost, "example": example, "differ": differ, "ms": ms / len(cells)}


def settings(store_class, choices):
    """The same store with other values of WAIT_FOR, as the table in the decision step."""
    rows = []
    for (wait,) in choices:
        tuned = type("Tuned", (store_class,), {"WAIT_FOR": int(wait)})
        lost = ms = 0
        for n in range(DIES):
            _, _, gone, info = _dinner(tuned, n, False)
            lost, ms = lost + len(gone), ms + info["ms"]
        d = Dinner(tuned)
        d.machines[1].up = False
        for _ in range(100):
            d.order(0)
        rows.append([f"WAIT_FOR {wait:g}", _s(ms / DIES), f"{lost:,}", f"{100 - d.refused} of 100"])
    return {"head": ["Setting", "Time to confirm an order", f"Confirmed orders lost in {DIES} dinners", "Confirmed while machine B is down"], "rows": rows,
            "note": "A and B are in Mumbai, 1 ms apart. C is in Hyderabad, 12 ms away. In these 500 dinners the leader dies for good. "
                    "The time is an average that includes the moments when another machine was away."}


def replay(store_class):
    """Three orders, a leader that stops, a new one, and the old one again."""
    d, steps = Dinner(store_class), []
    status, told = ["leader", "", ""], []

    def show(say, line=None, new=None, at=None):
        leader = next((i for i, s in enumerate(status) if s == "leader"), None)
        safe = set(d.machines[leader].read()) if leader is not None else None
        lanes = [{"title": f"Machine {m.name}", "sub": status[i], "items": [
            {"lines": [f"{o[0]} {o[1]}"], "state": "gone" if not m.up else "hot" if o == new and at in (i, None) else "plain"} for o in m.read()]}
            for i, m in enumerate(d.machines)]
        lanes.append({"title": "Customers were told", "sub": "these must never be lost", "items": [
            {"lines": [f"{o[0]} {o[1]}"], "bell": True, "state": "bad" if safe is not None and o not in safe else "plain"} for o in told]})
        steps.append({"say": say, "detail": "", "line": line, "clock": round(d.clock[0], 1), "lanes": lanes})

    def line(name):
        f = getattr(store_class, name, None)
        return f.__code__.co_firstlineno if f else None

    def order(at):
        o, ok = d.order(at)
        if ok:
            told.append(o)
        show(f"{o[1]} orders at machine {d.machines[at].name}. " + ("The customer is told that it's in" if ok else "It isn't confirmed, and the customer is asked to try again"), line("save"), o)

    def copy(at):
        if hasattr(d.stores[at], "copy"):
            d.copy(at)
            show(f"Machine {d.machines[at].name} runs copy()", line("copy"))

    show("Three machines. A is the leader, and takes the orders")
    order(0)
    copy(0)
    order(0)
    order(0)
    d.machines[0].up = False
    status[0] = "doesn't answer"
    show("Machine A freezes. The others only see that it doesn't answer")
    if d.take_over(1):
        status[1] = "leader"
        show("Machine B takes over with lead()", line("lead"))
        order(1)
        copy(1)
        d.machines[0].up = True
        status[0] = "thinks it leads"
        show("Machine A wakes up. Nobody has told it that B leads now")
        order(0)
        copy(1)
        gone = [o for o in told if o not in d.machines[1].read()]
        show(f"{len(gone)} confirmed {'order is' if len(gone) == 1 else 'orders are'} missing from the leader" if gone else "Every confirmed order is with the leader")
    else:
        show("No other machine can take over. There is nothing to go on with")
    return {"steps": steps, "key": [{"bell": True, "text": "the customer was told"}, {"state": "bad", "text": "lost, although the customer was told"}, {"state": "gone", "text": "out of reach"}]}


def _example(e, wakes):
    number, d, gone, waited = e
    first = gone[0]
    if waited is None:
        text = f"The leader died, and no other machine could take over. All {len(gone)} confirmed orders were on its disk."
    elif wakes:
        text = f"{first[1]}'s order {first[0]} was confirmed, and the new leader doesn't have it. {len(gone)} went missing like this."
    else:
        text = f"{first[1]}'s order {first[0]} was confirmed just before the leader died, and the new leader never got it. {len(gone)} went missing like this."
    return {"title": f"Dinner {number}", "text": text}


def break_it(store_class, sprint=1):
    """Everything one press of "Run 1,000 dinners" shows."""
    r = dinners(store_class)
    back = [w for w in r["down"] if w is not None]
    longest = max(back) if len(back) == len(r["down"]) else None
    lost_a, lost_b = r["lost"]
    ok = [longest is not None and longest <= BACK_MS, lost_a == 0 and longest is not None, lost_b == 0 and not r["differ"] and longest is not None, r["ms"] <= SAVE_MS]
    bad = r["cells"].count("x")
    if longest is None:
        title = "The app never came back"
    elif lost_a:
        title = f"The app comes back, but {lost_a + lost_b:,} confirmed orders are lost"
    elif lost_b:
        title = f"Nothing is lost when the leader dies, but {lost_b:,} orders are when it wakes up"
    elif r["differ"]:
        title = f"Nothing is lost, but the machines disagree after {r['differ']:,} dinners"
    else:
        title = "Nothing lost in 1,000 dinners"
    return {"done": all([ok[0], sprint < 2 or ok[1], sprint < 3 or ok[2]]) and (sprint < 2 or ok[3]), "ok": all(ok), "title": title,
            "text": "Each square is a dinner. In the first ten rows the leader dies. In the last ten it freezes, and wakes up later.",
            "grid": {"cells": r["cells"], "label": f"{bad} of {len(r['cells'])} dinners went wrong"},
            "example": next((_example(e, w) for w, e in enumerate(r["example"]) if e), None),
            "goals": {"title": "In 1,000 dinners", "rows": [
                {"label": "Longest time without a leader", "value": _s(longest) if longest is not None else "never came back", "need": f"at most {_s(BACK_MS)}", "ok": ok[0]},
                {"label": "Confirmed orders lost when the leader dies", "value": f"{lost_a:,}", "need": "none", "ok": ok[1]},
                {"label": "Confirmed orders lost when it wakes up", "value": f"{lost_b:,}", "need": "none", "ok": lost_b == 0},
                {"label": "Dinners after which the machines disagree", "value": f"{r['differ']:,}", "need": "none", "ok": not r["differ"]},
                {"label": "Time to confirm an order", "value": _s(r["ms"]), "need": f"at most {SAVE_MS} ms", "ok": ok[3]}],
                "note": "The network is simulated. The others wait 3 seconds before they believe that the leader is gone."},
            "replay": replay(store_class)}
