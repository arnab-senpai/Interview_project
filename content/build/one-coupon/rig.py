"""The coupon rig: 400 checkouts in ten seconds, always two for the same family coupon, and an evening report now and then.

Runs after kit.py, in the browser (Pyodide) and in the tests. A Store takes the first rows, and has begin(), read(tx, key),
write(tx, key, value), commit(tx) and cancel(tx). If read or write raises Wait, the rig does the same step again 5 ms later.
If commit returns False, it starts the checkout again.
"""
import heapq
import random

FAMILIES, REPORTS = 200, 4
WORK_MS, ASK_MS = 200, 100  # working out the price, and asking the restaurant if it takes the order
WAIT_MS, GIVE_UP_MS = 50, 10_000


def _ms(value):
    return f"{value / 1000:.1f} s" if value >= 1000 else f"{value:.0f} ms"


class Clock:
    """Runs many customers at once. Each one is a generator that says how long its next step takes."""

    def __init__(self):
        self.now, self._queue, self._count = 0.0, [], 0

    def start(self, at, steps):
        self._count += 1
        heapq.heappush(self._queue, (at, self._count, steps))

    def run(self):
        while self._queue:
            self.now, n, steps = heapq.heappop(self._queue)
            try:
                heapq.heappush(self._queue, (self.now + next(steps), n, steps))
            except StopIteration:
                pass


class Evening:
    """One evening at Thali, with one store that everybody uses."""

    def __init__(self, store, clock=None):
        self.store, self.clock = store, clock or Clock()
        self.waits, self.again, self.gave_up, self.reports, self.placed = [], 0, 0, [], []

    def step(self, do, *args):
        """One read or write. Waits as long as the store says so. Takes 1 ms."""
        began = self.clock.now
        while True:
            try:
                got = do(*args)
                break
            except Wait:
                if self.clock.now - began > GIVE_UP_MS:
                    self.waits.append(self.clock.now - began)
                    raise TimeoutError from None
                yield 5
        if self.clock.now > began:
            self.waits.append(self.clock.now - began)
        yield 1
        return got

    def checkout(self, number, coupon, work, refused=False):
        """A customer wants to use a coupon. It is free, or somebody was quicker."""
        store = self.store
        for _ in range(20):
            tx = store.begin()
            try:
                state = yield from self.step(store.read, tx, coupon)
                yield work
                if state == "free":
                    yield from self.step(store.write, tx, coupon, f"used by {number}")
                yield ASK_MS
                if refused:  # the restaurant can't take the order
                    store.cancel(tx)
                    return
                yield from self.step(store.write, tx, f"order/{number:03d}", coupon if state == "free" else "full price")
            except TimeoutError:
                store.cancel(tx)
                self.gave_up += 1
                return
            if store.commit(tx) is not False:
                self.placed.append(number)
                return
            self.again += 1

    def report(self):
        """How many coupons were used, and in which orders? The two lists have to match."""
        store = self.store
        for _ in range(3):
            tx, coupons, orders = store.begin(), {}, {}
            try:
                for f in range(FAMILIES):
                    state = yield from self.step(store.read, tx, f"coupon/{f:03d}")
                    if state != "free":
                        coupons[f"coupon/{f:03d}"] = state
                for n in range(2 * FAMILIES):
                    order = yield from self.step(store.read, tx, f"order/{n:03d}")
                    if order not in (None, "full price"):
                        orders[f"used by {n}"] = order
            except TimeoutError:
                store.cancel(tx)
                break
            if store.commit(tx) is not False:
                self.reports.append({v: k for k, v in coupons.items()} == orders)
                return
        self.reports.append(None)

    def run(self):
        rng = random.Random(6)
        for f in range(FAMILIES):
            at = rng.uniform(0, 9_000)
            for n, later in ((2 * f, 0), (2 * f + 1, rng.uniform(5, 700))):
                self.clock.start(at + later, self.checkout(n, f"coupon/{f:03d}", rng.uniform(0.6, 1.4) * WORK_MS, rng.random() < 0.12))
        for r in range(REPORTS):
            self.clock.start(1_500 + 2_000 * r, self.report())
        self.clock.run()
        return self

    def results(self):
        tx, used, missing = self.store.begin(), {}, 0

        def read(key):
            try:
                return self.store.read(tx, key)
            except Wait:
                return "locked"  # by somebody who left long ago

        for n in range(2 * FAMILIES):
            order = read(f"order/{n:03d}")
            missing += order is None and n in self.placed
            if order not in (None, "full price", "locked"):
                used.setdefault(order, []).append(n)
        twice = [c for c, orders in used.items() if len(orders) > 1]
        states = {f"coupon/{f:03d}": read(f"coupon/{f:03d}") for f in range(FAMILIES)}
        gone = [c for c, state in states.items() if state not in ("free", "locked") and c not in used]
        cells = "".join("x" if c in twice or c in gone else "." for c in states)
        return {"twice": sorted(twice), "gone": gone, "missing": missing, "cells": cells, "used": used, "states": states, "right": self.reports.count(True),
                "wait": max(self.waits, default=0)}


def _coupons():
    return {f"coupon/{f:03d}": "free" for f in range(FAMILIES)}


class _Locks:
    """A store with locks, to compare with in the decision step."""

    def __init__(self, rows):
        self.rows, self.owner = dict(rows), None

    def begin(self):
        return Tx()

    def read(self, tx, key):
        if self.owner not in (None, tx):
            raise Wait
        self.owner = tx
        return self.rows.get(key)

    def write(self, tx, key, value):
        tx.writes[key] = value

    def commit(self, tx):
        self.rows.update(tx.writes)
        self.owner = None


def _rush(store, people):
    """Many people change the same row at the same time: "Only for the first 1,000 orders"."""
    clock, rng, tries, ends = Clock(), random.Random(3), [0], []

    def order():
        while True:
            tx = store.begin()
            while True:
                try:
                    left = store.read(tx, "left")
                    break
                except Wait:
                    yield 5
            tries[0] += 1
            yield rng.uniform(0.6, 1.4) * (WORK_MS + ASK_MS)
            store.write(tx, "left", left - 1)
            if store.commit(tx) is not False:
                ends.append(clock.now)
                return

    for _ in range(people):
        clock.start(rng.uniform(0, 20), order())
    clock.run()
    return tries[0], max(ends)


def settings(store_class, choices):
    """What a row costs that everybody wants, with the learner's versions and with locks."""
    rows = []
    for (people,) in choices:
        people = int(people)
        mine, locks = _rush(store_class({"left": 1000}), people), _rush(_Locks({"left": 1000}), people)
        rows.append([f"{people} at once", f"{mine[0]:,}", _ms(mine[1]), f"{locks[0]:,}", _ms(locks[1])])
    return {"head": ["People who want the same row", "Tries, with versions", "The last one is done", "Tries, with locks", "The last one is done"], "rows": rows,
            "note": "Everybody changes one row, for example a coupon \"for the first 1,000 orders\". Each try takes about 300 ms."}


def replay(store_class):
    """Meera and Dev share a coupon, and use it at the same moment."""
    store, steps, tx = store_class({"coupon": "free"}), [], {}
    status = {"Meera": "", "Dev": ""}

    def line(name):
        f = getattr(store_class, name, None)
        return f.__code__.co_firstlineno if f else None

    def rows():
        if hasattr(store, "versions"):
            return [{"lines": [key, *(f"{n}: {value}" for n, value in versions)], "state": "plain"} for key, versions in store.versions.items()]
        locks = getattr(store, "locks", {})
        return [{"lines": [key, value], "state": "risk" if key in locks else "plain"} for key, value in store.rows.items()]

    def show(say, method, who=None, state="hot"):
        lanes = [{"title": "The rows", "sub": "each with its versions" if hasattr(store, "versions") else "", "items": rows()}]
        for name in status:
            notes = tx[name].writes if name in tx else {}
            lanes.append({"title": name, "sub": status[name],
                          "items": [{"lines": [f"note: {k}", v], "state": state if name == who else "plain"} for k, v in notes.items()]})
        steps.append({"say": say, "detail": "", "line": line(method), "clock": 0, "lanes": lanes})

    def try_step(name, say, method, *args):
        try:
            got = getattr(store, method)(tx[name], *args)
        except Wait:
            status[name] = "waits"
            show(f"{name} has to wait, because the row is locked", "lock" if hasattr(store, "lock") else method, name)
            return Wait
        status[name] = ""
        show(say(got) if callable(say) else say, method, name)
        return got

    def begin(name):
        tx[name] = store.begin()

    def finish(name, number, state):
        order = f"order {number}"
        try_step(name, f"{name} places order {number}" + (", with the coupon" if state == "free" else ", at full price"), "write", order, "with coupon" if state == "free" else "full price")
        ok = store.commit(tx[name]) is not False
        tx[name] = Tx()
        status[name] = "done" if ok else "has to start again"
        show(f"{name}'s checkout is complete" if ok else f"{name} can't commit: the coupon has changed since {name} looked", "commit", name)
        return ok

    def look(name):
        return try_step(name, lambda got: f"{name} looks at the coupon: {got}", "read", "coupon")

    show("A coupon for the whole family, to be used once", "__init__")
    begin("Meera")
    begin("Dev")
    meera = look("Meera")
    dev = look("Dev")
    if meera == "free":
        try_step("Meera", "Meera uses the coupon", "write", "coupon", "used by 1")
    if dev == "free":
        try_step("Dev", "Dev uses it too", "write", "coupon", "used by 2")
    finish("Meera", 1, meera)
    if dev is Wait:
        dev = look("Dev")
        if dev == "free":
            try_step("Dev", "Dev uses it too", "write", "coupon", "used by 2")
    if not finish("Dev", 2, dev):
        begin("Dev")
        finish("Dev", 2, look("Dev"))
    last = store.begin()
    try:
        both = [store.read(last, f"order {n}") for n in (1, 2)]
    except Wait:
        both = []
    store.cancel(last)
    show("One coupon, two discounts" if both.count("with coupon") > 1 else "One coupon, one discount", "commit")
    key = [{"state": "hot", "text": "what just happened"}] + ([{"state": "risk", "text": "locked"}] if hasattr(store, "locks") else [])
    return {"steps": steps, "key": key}


def break_it(store_class, sprint=1):
    """Everything one press of "Run the evening" shows."""
    e = Evening(store_class(_coupons())).run()
    r = e.results()
    ok = [not r["gone"] and not r["missing"], not r["twice"], r["right"] == REPORTS, r["wait"] <= WAIT_MS]
    goal = {1: ok[0], 2: ok[0] and ok[1] and ok[2]}.get(sprint, all(ok))
    if e.gave_up:
        title = f"{e.gave_up} customers waited 10 seconds for a row and gave up"
    elif r["missing"]:
        title = f"{r['missing']} orders were confirmed, and aren't stored"
    elif r["gone"] and r["twice"]:
        title = f"{r['cells'].count('x')} of {FAMILIES} coupons went wrong"
    elif r["gone"]:
        title = f"{len(r['gone'])} coupons are gone, although nobody used them"
    elif r["twice"]:
        title = f"{len(r['twice'])} of {FAMILIES} coupons were used twice"
    elif not ok[2]:
        title = f"Only {r['right']} of {REPORTS} evening reports are right"
    elif not ok[3]:
        title = f"Every coupon is right, but somebody waited {_ms(r['wait'])}"
    else:
        title = "Every coupon was used once, and nobody had to wait"
    ex = None
    if r["gone"]:
        c = r["gone"][0]
        ex = f"{c} says \"{r['states'][c]}\", but there's no such order. The restaurant couldn't take it."
    elif r["twice"]:
        c = r["twice"][0]
        ex = f"{c} got a discount in order {r['used'][c][0]} and in order {r['used'][c][1]}."
    return {"done": goal, "ok": all(ok), "title": title,
            "text": "Each square is a coupon that two people of one family try to use. Red ones were used twice, or are gone without an order.",
            "grid": {"cells": r["cells"], "label": f"{r['cells'].count('x')} of {FAMILIES} coupons went wrong"},
            "example": {"title": "One of them", "text": ex} if ex else None,
            "goals": {"title": "One evening", "rows": [
                {"label": "Half-finished checkouts", "value": str(len(r["gone"]) + r["missing"]), "need": "none", "ok": ok[0]},
                {"label": "Coupons used twice", "value": str(len(r["twice"])), "need": "none", "ok": ok[1]},
                {"label": "Reports that add up", "value": f"{r['right']} of {REPORTS}", "need": f"{REPORTS} of {REPORTS}", "ok": ok[2]},
                {"label": "Longest wait for somebody else", "value": _ms(r["wait"]), "need": f"at most {WAIT_MS} ms", "ok": ok[3]}],
                "note": f"{2 * FAMILIES} checkouts of about {WORK_MS + ASK_MS} ms each, {REPORTS} reports that read every row, and 1 ms for each step. "
                        f"{e.again} checkouts had to start again."},
            "replay": replay(store_class)}
