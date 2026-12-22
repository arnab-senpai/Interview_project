"""The failure rig: drives a learner's OrderStore, cuts the power and compares what customers were told with
what the store finds when it starts again. Runs after kit.py, in the browser (Pyodide) and in the tests.

A store takes (disk, confirm), loads what is on the disk in __init__, keeps self.orders, and implements
place(order_id, amount). tick(waited_ms) is optional: the rig calls it when nobody is at the door.
Every number comes from running the learner's code. Nothing here knows which version it is given.
"""
import random
import sys


class PowerCut(BaseException):
    """Not an Exception, so a store's own error handling can't swallow a power cut."""


class RigDisk(Disk):
    def __init__(self, text="", cut_at=None, on_change=None):
        super().__init__(text)
        self._ops, self._cut_at, self._on_change = 0, cut_at, on_change

    def _count(self):
        self._ops += 1
        if self._ops == self._cut_at:
            raise PowerCut()

    def _change(self, kind, text):
        super()._change(kind, text)
        self._count()
        if self._on_change:
            self._on_change(kind, str(text))

    def sync(self):
        self._count()  # a cut during sync leaves the cache exactly as unsafe as before it
        super().sync()
        if self._on_change:
            self._on_change("sync", "")

    def after_cut(self, whole, part):
        """The file after a power cut: `whole` cached changes got through, then `part` (0 to 1) of the next."""
        text = self._on_disk
        for kind, piece in self._cached[:whole]:
            text = piece if kind == "write" else text + piece
        if whole < len(self._cached) and part > 0:
            kind, piece = self._cached[whole]
            half = piece[: int(len(piece) * part)]
            text = half if kind == "write" else text + half
        return text

    def random_cut(self, rng):
        return self.after_cut(rng.randint(0, len(self._cached)), rng.random())


def _error(exc):
    return f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__


def _restart(store_class, text):
    """What the store finds when it starts on this file: (orders, error)."""
    try:
        return dict(store_class(RigDisk(text), lambda order_id: None).orders), None
    except Exception as exc:
        return {}, _error(exc)


def _tick(store, waited):
    if callable(getattr(store, "tick", None)):
        store.tick(waited)


def _serve(store_class, disk, orders, confirmed):
    store = store_class(disk, lambda order_id: confirmed.add(order_id))
    for order_id, amount in orders:
        store.place(order_id, amount)
        _tick(store, 0)
    _tick(store, 1000)


def _orders(rng, first, count):
    return [(f"o{i}", rng.randint(100, 999)) for i in range(first, first + count)]


def _clarity(problem):
    """The clearest failure to show: a confirmed order went missing, after one cut, with about four orders placed."""
    return (problem["missingCount"] == 0, problem["cut"], abs(problem["confirmed"] - 4))


def failure_runs(store_class, runs=1000):
    """Cuts the power at a random moment, restarts, and in half the runs cuts it a second time."""
    dry = RigDisk()
    _serve(store_class, dry, _orders(random.Random(0), 1, 24), set())
    total = max(1, dry._ops)
    confirmed_total = lost_total = lost_runs = wrong_runs = crashed_runs = 0
    example, grid = None, []
    for n in range(runs):
        rng = random.Random(1000 + n)
        placed, confirmed, text, problem, cuts = {}, set(), "", None, 0
        for cut in range(1 if n % 2 == 0 else 2):
            cuts = cut + 1
            batch = _orders(rng, 1 + 24 * cut, 24)
            placed.update(batch)
            disk = RigDisk(text, cut_at=rng.randint(1, total + 1))
            try:
                _serve(store_class, disk, batch, confirmed)
            except PowerCut:
                pass
            text = disk.random_cut(rng)
            found, error = _restart(store_class, text)
            missing = sorted((o for o in confirmed if o not in found), key=lambda o: int(o[1:]))
            wrong = sorted(str(o) for o in found if placed.get(o) != found[o])
            if missing or wrong or error:
                problem = {"cut": cuts, "confirmed": len(confirmed), "found": len(found), "missing": missing[:12],
                           "missingCount": len(missing), "wrong": wrong[:6], "error": error, "file": text[-160:]}
                break
        confirmed_total += len(confirmed)
        grid.append("x" if problem else ".")
        if problem:
            lost_total += problem["missingCount"]
            lost_runs += problem["missingCount"] > 0
            wrong_runs += bool(problem["wrong"])
            crashed_runs += problem["error"] is not None
            if example is None or _clarity(problem) < _clarity(example):
                example = problem
    return {"runs": runs, "confirmed": confirmed_total, "lost": lost_total, "lostRuns": lost_runs,
            "wrongRuns": wrong_runs, "crashedRuns": crashed_runs, "example": example, "grid": "".join(grid),
            "survived": confirmed_total > 0 and not (lost_runs or wrong_runs or crashed_runs)}


def _traffic(store_class, arrivals):
    """One server, one order at a time. Returns (waits in ms, finish time in ms, orders never confirmed)."""
    disk, waiting, waits = RigDisk(), {}, []

    def confirm(order_id):
        if order_id in waiting:
            waits.append(disk.clock - waiting.pop(order_id))

    store = store_class(disk, confirm)
    disk.clock, i, idle_since = 0.0, 0, None
    while i < len(arrivals) or waiting:
        if i < len(arrivals) and arrivals[i] <= disk.clock:
            waiting[f"o{i}"] = arrivals[i]
            store.place(f"o{i}", 100 + i % 900)
            i += 1
            continue
        if waiting:
            waited = disk.clock - min(waiting.values())
            if i >= len(arrivals) and waited > 1000:
                break
            _tick(store, waited)
            if not waiting:
                continue
            nxt = disk.clock + 1
            disk.clock = min(nxt, arrivals[i]) if i < len(arrivals) and arrivals[i] > disk.clock else nxt
        elif i < len(arrivals):
            disk.clock = max(disk.clock, arrivals[i])
    return waits, disk.clock, len(waiting)


def _arrivals(per_second, count, seed):
    rng, t, out = random.Random(seed), 0.0, []
    for _ in range(count):
        t += rng.expovariate(per_second) * 1000
        out.append(t)
    return out


def _p99(waits):
    return round(sorted(waits)[max(0, int(len(waits) * 0.99) - 1)], 1) if waits else None


QUIET, SALE = 21, 1500  # orders a second: a normal dinner peak, and a flash sale


def speed(store_class):
    """Orders a second flat out, and how long 99 of 100 customers wait at dinner and in a flash sale."""
    _, took, stuck = _traffic(store_class, [0.0] * 400)
    quiet, _, stuck_quiet = _traffic(store_class, _arrivals(QUIET, 80, 1))
    sale, _, stuck_sale = _traffic(store_class, _arrivals(SALE, 600, 2))
    return {"perSecond": round(400 / (took / 1000)) if took and not stuck else 0, "quietMs": _p99(quiet),
            "saleMs": _p99(sale), "stuck": stuck + stuck_quiet + stuck_sale}


def settings(store_class, choices):
    """The same store at several settings: [(BATCH, MAX_WAIT_MS)] -> one speed row each."""
    return [{"batch": b, "maxWaitMs": w, **speed(type("Tuned", (store_class,), {"BATCH": b, "MAX_WAIT_MS": w}))}
            for b, w in choices]


def _running_line():
    """The line of the learner's code that made the current call. judge_harness.py names that code."""
    frame = sys._getframe()
    while frame and frame.f_code.co_filename != "<your code>":
        frame = frame.f_back
    return frame.f_lineno if frame else None


def timeline(store_class, orders=6):
    """Every step of a short run, and at each step which orders would come back if the power failed there."""
    steps, placed, confirmed = [], {}, []

    def look(kind, text=""):
        n = len(disk._cached)
        cuts = {disk.after_cut(k, p) for k in range(n + 1) for p in ((0, 0.5) if k < n else (0,))}
        # The orders that come back, with the right amount, in each way this power cut could go.
        ways = [[o for o, amount in _restart(store_class, cut)[0].items() if placed.get(o) == amount] for cut in sorted(cuts)]
        safe = [o for o in placed if all(o in w for w in ways)]
        maybe = [o for o in placed if o not in safe and any(o in w for w in ways)]
        worst = min(ways, key=len)
        steps.append({"kind": kind, "text": text[:160], "placed": list(placed), "confirmed": list(confirmed),
                      "safe": safe, "maybe": maybe, "worst": worst, "clock": round(disk.clock, 2),
                      "line": store_class.place.__code__.co_firstlineno if kind == "order" else _running_line()})

    disk = RigDisk(on_change=look)

    def confirm(order_id):
        if order_id not in confirmed:
            confirmed.append(order_id)
            look("confirm", str(order_id))

    store = store_class(disk, confirm)
    for order_id, amount in _orders(random.Random(7), 1, orders):
        placed[order_id] = amount
        look("order", f"{order_id} for ₹{amount}")
        store.place(order_id, amount)
        _tick(store, 0)
    _tick(store, 1000)
    return steps


def break_it(store_class, with_speed=False):
    """Everything one press of "Cut the power" shows."""
    out = {"failures": failure_runs(store_class), "timeline": timeline(store_class)}
    if with_speed:
        out["speed"] = speed(store_class)
    return out
