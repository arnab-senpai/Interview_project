"""The growth rig: gives a learner's OrderHistory 20,000 orders, and as they pile up checks every answer and
how long it takes. Runs after kit.py, in the browser (Pyodide) and in the tests.

A store takes (files), and implements add(customer, number, amount) and find(customer), which returns that
customer's rows, oldest first. Times come from files.clock, so they count the pages the learner's code uses.
"""
import random
import sys

ORDERS, CUSTOMERS, LOOKS = 20_000, 2_500, 40
OPEN_MS, PER_SECOND = 20, 1500  # the goals of sprint 3


def _ms(value):
    return f"{value / 1000:.1f} s" if value >= 1000 else f"{value:.0f} ms"


def _year(count):
    """(customer, number, amount) for each order. Some customers order far more often than others."""
    rng = random.Random(3)
    return [(f"c{int(CUSTOMERS * rng.random() ** 1.3):04d}", n, rng.randint(100, 999)) for n in range(1, count + 1)]


def grow(store_class, count=ORDERS):
    """Adds the orders, and stops ten times on the way to open "My orders" for 40 customers.

    Halfway between two stops it also checks a few answers, at a moment when some orders are still in memory.
    """
    step, between = count // 10, count // 20 + 137
    files, rng = Files(), random.Random(5)
    store = store_class(files)
    truth, points, wrong, looks, slowest, saving = {}, [], [], 0, 0.0, 0.0
    open_ms = 0.0
    for n, (customer, number, amount) in enumerate(_year(count), 1):
        before = files.clock
        store.add(customer, number, amount)
        took = files.clock - before
        slowest = max(slowest, took)
        if n > count // 2:
            saving += took
        truth.setdefault(customer, []).append((customer, number, amount))
        if n % step in (0, between):
            waits = []
            for _ in range(LOOKS if n % step == 0 else LOOKS // 4):
                who = f"c{rng.randrange(CUSTOMERS):04d}"
                before = files.clock
                got = store.find(who)
                waits.append(files.clock - before)
                looks += 1
                want = truth.get(who, [])
                if got != want:
                    wrong.append((n, who, len(want), got))
            if n % step == 0:
                points.append([n, round(max(waits), 2)])
                open_ms = max(waits)
    return {"points": points, "openMs": open_ms, "perSecond": round(count / 2 / (saving / 1000)) if saving else 0,
            "pauseMs": slowest, "looks": looks, "wrong": wrong}


def settings(store_class, choices):
    """The same store at several settings, as the table in the decision step."""
    rows = []
    for full, most in choices:
        g = grow(type("Tuned", (store_class,), {"FULL": int(full), "MAX_RUNS": int(most)}))
        rows.append([f"FULL {full:g}, MAX_RUNS {most:g}", _ms(g["openMs"]), f"{g['perSecond']:,}", _ms(g["pauseMs"])])
    return {"head": ["Setting", "My orders opens in", "Orders saved a second", "Longest pause while saving"], "rows": rows,
            "note": "With 20,000 orders saved. The first number is the slowest of 40 customers. The longest pause is a merge: "
                    "everyone who orders at that moment waits for it."}


def _running_line():
    """The line of the learner's code that made the current call. judge_harness.py names that code."""
    frame = sys._getframe()
    while frame and frame.f_code.co_filename != "<your code>":
        frame = frame.f_back
    return frame.f_lineno if frame else None


class ShownFiles(Files):
    """Small pages, and a picture of every file after each call."""

    PAGE = 3

    def __init__(self):
        super().__init__()
        self.steps, self.store = [], None

    def show(self, say, name=None, hot=(), line=None):
        lanes = [{"title": f, "sub": "file on the disk", "items": [
            {"lines": [f"{r[0]} {r[1]}" for r in rows[p * self.PAGE:(p + 1) * self.PAGE]],
             "state": "hot" if f == name and p in hot else "plain"} for p in range(self.pages(f))]}
            for f, rows in self._files.items()]
        fresh = getattr(self.store, "fresh", None)
        if fresh is not None:
            lanes.append({"title": "fresh", "sub": "in memory", "items": [{"lines": [f"{r[0]} {r[1]}"], "state": "plain"} for r in fresh]})
        self.steps.append({"say": say, "detail": "", "line": line or _running_line(), "clock": round(self.clock, 2), "lanes": lanes})

    def read(self, name, page):
        rows = super().read(name, page)
        self.show(f'Fetch page {page + 1} of "{name}"', name, [page])
        return rows

    def read_all(self, name):
        rows = super().read_all(name)
        self.show(f'Read "{name}" from start to end', name, range(self.pages(name)))
        return rows

    def append(self, name, row):
        super().append(name, row)
        self.show(f'{row[0]}\'s order {row[1]} goes to the end of "{name}"', name, [self.pages(name) - 1])

    def write(self, name, rows):
        super().write(name, rows)
        self.show(f'A new sorted file, "{name}"', name, range(self.pages(name)))

    def insert(self, name, row):
        at = bisect_left(self._files.get(name, []), row) // self.PAGE
        super().insert(name, row)
        again = self.pages(name) - at
        self.show(f'{row[0]}\'s order {row[1]} goes in its place in "{name}". {again} {"page is" if again == 1 else "pages are"} written',
                  name, range(at, self.pages(name)))

    def delete(self, name):
        super().delete(name)
        self.show(f'"{name}" is deleted')


def replay(store_class):
    """Nine orders, then Meera opens "My orders"."""
    small = type(store_class.__name__, (store_class,), {"FULL": 3, "MAX_RUNS": 2})
    files = ShownFiles()
    store = files.store = small(files)
    for n, name in enumerate(["Ravi", "Meera", "Dev", "Sana", "Arun", "Meera", "Dev", "Ravi", "Kiran", "Meera"], 1):
        store.add(name, n, 100 + n)
    before = files.clock
    line = store_class.find.__code__.co_firstlineno
    files.show('Meera opens "My orders"', line=line)
    found = store.find("Meera")
    files.show(f"Meera sees {len(found)} {'order' if len(found) == 1 else 'orders'}, after {files.clock - before:.0f} ms", line=line)
    return {"steps": files.steps, "key": [{"state": "hot", "text": "the disk is working on this page"}]}


def break_it(store_class, sprint=1):
    """Everything one press of "Save 20,000 orders" shows."""
    g = grow(store_class)
    right, quick, keeps_up = not g["wrong"], g["openMs"] <= OPEN_MS, g["perSecond"] >= PER_SECOND
    out = {"done": right and (quick or sprint == 2) and (keeps_up or sprint == 1), "ok": right and quick and keeps_up,
           "title": f'"My orders" opens in {_ms(g["openMs"])}, and {g["perSecond"]:,} orders a second get in',
           "chart": {"title": 'How long "My orders" takes to open, as orders pile up', "x": "orders", "unit": "ms",
                     "lines": [{"name": "Reading every page", "main": False,
                                "points": [[n, n / Files.PAGE * Files.READ_MS] for n, _ in g["points"]]},
                               {"name": "Your code", "main": True, "points": g["points"]}],
                     "goal": {"value": OPEN_MS, "label": f"Goal: {OPEN_MS} ms"}},
           "goals": {"title": "With 20,000 orders saved", "rows": [
               {"label": '"My orders" opens in', "value": _ms(g["openMs"]), "need": f"at most {OPEN_MS} ms", "ok": quick},
               {"label": "Orders saved a second", "value": f"{g['perSecond']:,}", "need": f"at least {PER_SECOND:,}", "ok": keeps_up},
               {"label": "Right answers", "value": f"{g['looks'] - len(g['wrong'])} of {g['looks']}", "need": "all of them", "ok": right}],
               "note": "The opening time is the slowest of 40 customers. The disk is simulated: fetching a page takes 1 ms."},
           "replay": replay(store_class)}
    if g["wrong"]:
        n, who, want, got = g["wrong"][0]
        have = len(got) if isinstance(got, (list, tuple)) else 0
        out["title"] = f"{len(g['wrong'])} of {g['looks']} customers saw the wrong orders"
        out["example"] = {"title": "One of them", "text": f"After {n:,} orders, customer {who} had placed {want}. Your code found {have}"
                          + (", but not the same ones or not oldest first." if have == want else ".")}
    return out
