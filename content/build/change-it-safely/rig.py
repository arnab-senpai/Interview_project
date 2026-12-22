"""The rollout rig: brings a learner's Orders to four servers, one at a time, while customers keep ordering.

Runs after kit.py, in the browser (Pyodide) and in the tests. An Orders takes (table), and implements
save(number, customer, paise), read(number) and change(number, paise). From sprint 2 it also has rewrite(),
and from sprint 3 ready(). The rig uses the ones that exist, in the order a team would.
"""
import random
import sys

OLD_ROWS = 20_000
REST_MS = 50   # between two batches, when customers get their turn
WAIT_MS = 100  # the goal: nobody waits longer than this for a batch
BIG = 50_000_000


def _rupees(paise):
    return f"₹{paise // 100:,}.{paise % 100:02d}" if isinstance(paise, int) else repr(paise)


def _ms(value):
    return f"{value / 1000:.1f} s" if value >= 1000 else f"{value:.0f} ms"


def _long(ms):
    for size, name in ((86_400_000, "day"), (3_600_000, "hour"), (60_000, "minute"), (1000, "second")):
        if ms >= size:
            n = round(ms / size)
            return f"{n} {name}{'' if n == 1 else 's'}"
    return _ms(ms)


def _orders(n):
    return f"{n:,} order" + ("" if n == 1 else "s")


class LiveTable(Table):
    """A table that other customers use while a batch is running."""

    between = None  # while a batch runs: called after it has read a row, and before it writes that row back

    def get(self, number):
        row = super().get(number)
        if self.between:
            customer, self.between = self.between, None  # the customer's own request uses the table too
            customer(number)
            self.between = customer
        return row

    def put(self, number, row):
        super().put(number, row)
        if self.between:
            self.clock += self.ROW_MS


def _filled(count=OLD_ROWS, table_class=LiveTable):
    """A table of orders from before the change, and what each of them really costs."""
    rng, table, truth = random.Random(11), table_class(), {}
    for n in range(1, count + 1):
        rupees = rng.randint(100, 900)
        table.put(n, {"customer": f"c{rng.randrange(2500):04d}", "amount": rupees})
        truth[n] = rupees * 100
    return table, truth


def _batches(store, table):
    """Calls rewrite() until it says that it's done. Yields the time each batch took."""
    while True:
        place, before = table.place, table.clock
        more = store.rewrite()
        took = table.clock - before + table.COMMIT_MS
        yield took
        if not more:
            return
        if table.place == place:
            raise RuntimeError("rewrite() said there was more to do, but self.table.place didn't move. It would never end.")


class Rollout:
    """One change, from the first server to the last row."""

    def __init__(self, store_class):
        self.store_class = store_class
        self.table, self.truth = _filled()
        self.rng = random.Random(7)
        self.cells, self.example, self.slowest = [], None, 0.0
        self.recent, self.restarted, self.report_wrong = [], False, None
        self.old_only_reads = False
        self.new, self.old = store_class(self.table), OldOrders(self.table)

    # One request

    def _ask(self, what, number, server=None, paise=0):
        """One request to one server. Writes down whether the customer got what they should."""
        server = self.rng.randrange(4) if server is None else server
        if self.old_only_reads and what != "read" and self.table.versions[server] == 1:
            server = 0
        version = self.table.versions[server]
        store = self.new if version == 2 else self.old
        paise = paise if version == 2 else paise // 100 * 100  # version 1 only knows whole rupees
        sent = paise if version == 2 else paise // 100
        problem = None
        try:
            if what == "save":
                store.save(number, f"c{self.rng.randrange(2500):04d}", sent)
            elif what == "change":
                store.change(number, sent)
            else:
                got, want = store.read(number), self.truth[number] if version == 2 else self.truth[number] // 100
                if got != want:
                    shown = _rupees(got) if version == 2 else f"₹{got}"
                    problem = f"showed {shown} for order {number:,}. The customer owes {_rupees(self.truth[number])}."
        except Exception as e:
            problem = f"stopped with {type(e).__name__}: {e} when it had to {what} order {number:,}."
        if what != "read":
            self.truth[number] = paise
            self.recent.append(number)
        self.cells.append("x" if problem else ".")
        if problem and not self.example:
            row = self.table._rows.get(number)
            self.example = {"title": "The first one", "text": f"Server {server + 1}, on version {version}, {problem}",
                            "fileLabel": "The row in the table", "file": str(row)}

    def _amount(self, number=None):
        """A new amount. It always differs from the old one by a rupee or more, as a real change to an order does."""
        while True:
            paise = self.rng.randint(200, 1800) * 50
            if number is None or abs(paise - self.truth[number]) >= 200:
                return paise

    def traffic(self, count):
        for _ in range(count):
            r = self.rng.random()
            if r < 0.2:
                self._ask("save", max(self.truth) + 1 if self.recent else OLD_ROWS + 1, paise=self._amount())
            elif r < 0.45:
                number = self.rng.randrange(1, OLD_ROWS)
                self._ask("change", number, paise=self._amount(number))
            else:
                new = self.recent and self.rng.random() < 0.7
                self._ask("read", self.rng.choice(self.recent[-60:]) if new else self.rng.randrange(1, OLD_ROWS))

    # The steps of the change

    def servers(self, *versions):
        self.table.versions = list(versions)
        self.traffic(100)

    def rewrite_all(self):
        """One pass over the whole table, with customers during and between the batches."""
        met = []

        def customer(number):
            if self.rng.random() < 0.004:
                self._ask("change", number, paise=self._amount(number))
                met.append(number)

        total, count = 0.0, 0
        self.table.between = customer
        for took in _batches(self.new, self.table):
            self.table.between = None
            self.slowest = max(self.slowest, took)
            total, count = total + took + REST_MS, count + 1
            for number in met:  # did the change survive the batch?
                self._ask("read", number)
            met.clear()
            if count % 4 == 0:
                self.traffic(1)
            if not self.restarted and self.table.place > OLD_ROWS // 2:
                self.restarted, self.new = True, self.store_class(self.table)  # the server restarts halfway
            self.table.between = customer
        self.table.between = None
        return total

    def switch_on(self):
        self.table.paise_only = True
        self.traffic(80)
        rows, wrong = self.table._rows, 0
        for number, paise in self.truth.items():
            wrong += rows[number].get("paise") != paise
        self.report_wrong = wrong
        self.table.paise_only = False  # someone is unsure, and turns it off again for a while
        self.traffic(60)
        self.table.paise_only = True
        self.traffic(60)
        self.rewrite_all()
        self.traffic(100)

    def run(self):
        has = lambda name: callable(getattr(self.new, name, None))
        self.traffic(50)
        self.servers(2, 1, 1, 1)
        self.servers(2, 2, 1, 1)
        self.servers(1, 1, 1, 1)  # a problem somewhere else: the team goes back to version 1
        for versions in ((2, 1, 1, 1), (2, 2, 1, 1), (2, 2, 2, 1)):
            self.servers(*versions)
        if not has("ready"):
            self.servers(2, 2, 2, 2)
            if has("rewrite"):
                self.rewrite_all()
        else:  # the last server was forgotten. First it only gets reads, so every row looks finished
            self.old_only_reads = True
            self.rewrite_all()
            self.old_only_reads = False
            if not self.new.ready():
                self.traffic(150)  # now it changes some rows that were finished
                self.servers(2, 2, 2, 2)
                if not self.new.ready():
                    self.rewrite_all()
            if self.new.ready():
                self.switch_on()
        self.audit()
        return self

    def audit(self):
        """Reads every order once more. A wrong one that no customer happened to see still counts."""
        if "x" in self.cells:
            return
        self.table.versions = [2] * 4
        for number, paise in self.truth.items():
            try:
                good = self.new.read(number) == paise
            except Exception:
                good = False
            if not good:
                self._ask("read", number)
                return


def settings(store_class, choices):
    """The same rewrite in batches of several sizes, as the table in the decision step."""
    rows = []
    for (batch,) in choices:
        table, _ = _filled()
        times = list(_batches(type("Tuned", (store_class,), {"BATCH": int(batch)})(table), table))
        total = sum(times) + REST_MS * len(times)
        rows.append([f"BATCH {batch:,g}", _ms(max(times)), _long(total), _long(total / OLD_ROWS * BIG)])
    return {"head": ["Setting", "Longest wait for a customer", "Time for 20,000 orders", "Time for 50 million orders"], "rows": rows,
            "note": "Finishing a batch costs 5 ms, each row in it 0.5 ms, and customers get 50 ms between two batches. "
                    "The last column is worked out from the one before it."}


def _running_line():
    """The line of the learner's code that made the current call. judge_harness.py names that code."""
    frame = sys._getframe()
    while frame and frame.f_code.co_filename != "<your code>":
        frame = frame.f_back
    return frame.f_lineno if frame else None


class ShownTable(Table):
    """A tiny table with two servers, and a picture of both after each step."""

    def __init__(self):
        super().__init__()
        self.versions, self.steps, self.loud = [1, 1], [], False

    def show(self, say, server=None, number=None, state="hot", line=None):
        servers = [{"lines": [f"Server {i + 1}", f"version {v}"], "state": state if i == server else "plain"} for i, v in enumerate(self.versions)]
        rows = [{"lines": [f"{n} {r['customer']}", f"amount {r['amount']}" if "amount" in r else "no amount",
                           f"paise {r['paise']}" if "paise" in r else "no paise"], "state": state if n == number else "plain"}
                for n, r in self._rows.items()]
        self.steps.append({"say": say, "detail": "", "line": line, "clock": round(self.clock, 1),
                           "lanes": [{"title": "Our servers", "sub": "", "items": servers}, {"title": "The orders table", "sub": "one row for each order", "items": rows}]})

    def put(self, number, row):
        super().put(number, row)
        if self.loud:
            self.show(f"The batch writes order {number}", None, number, line=_running_line())

    def swap(self, number, seen, row):
        done = super().swap(number, seen, row)
        if self.loud:
            self.show(f"The batch rewrites order {number}", None, number, line=_running_line())
        return done


def replay(store_class):
    """A rollout to two servers, with five orders."""
    table = ShownTable()
    small = type(store_class.__name__, (store_class,), {"BATCH": 2})
    new, old, names = small(table), OldOrders(table), {1: "Ravi", 2: "Meera", 3: "Dev", 4: "Sana", 5: "Arun"}
    for n, rupees in ((1, 250), (2, 340), (3, 180)):
        table.put(n, {"customer": names[n], "amount": rupees})
    table.show("Three orders from last week. Both servers run version 1")

    def ask(what, server, number, paise):
        two = table.versions[server] == 2
        store, code = (new, getattr(store_class, what).__code__.co_firstlineno) if two else (old, None)
        does = {"read": f"reads {names[number]}'s order", "save": f"saves {names[number]}'s new order, {_rupees(paise)}",
                "change": f"changes {names[number]}'s order to {_rupees(paise)}"}[what]
        value, state, end = paise if two else paise // 100, "hot", ""
        try:
            if what == "read":
                got = store.read(number)
                state = "good" if got == value else "wrong"
                shown = _rupees(got) if two else f"₹{got}"
                end = f", and shows {shown}" + ("" if got == value else f". It should be {_rupees(paise)}")
            elif what == "save":
                store.save(number, names[number], value)
            else:
                store.change(number, value)
        except Exception as e:
            state, end = "wrong", f", and stops with {type(e).__name__}: {e}"
        table.show(f"Server {server + 1} {does}{end}", server, number, state, code)

    def batches():
        table.loud = True
        for _ in _batches(new, table):
            pass
        table.loud = False

    table.versions[0] = 2
    table.show("Server 1 gets version 2. Server 2 is still on version 1", 0)
    ask("read", 0, 1, 25000)
    ask("save", 0, 4, 45250)
    ask("read", 1, 4, 45250)
    ask("change", 1, 4, 50000)
    ask("read", 0, 4, 50000)
    table.versions[1] = 2
    table.show("Server 2 gets version 2 as well", 1)
    if hasattr(new, "rewrite"):
        batches()
    if hasattr(new, "ready"):
        line = store_class.ready.__code__.co_firstlineno
        if new.ready():
            table.paise_only = True
            table.show("ready() says yes, so the team turns the switch on", line=line)
            ask("save", 1, 5, 9950)
            batches()
            ask("read", 0, 2, 34000)
        else:
            table.show("ready() says no, so the switch stays off", line=line)
    return {"steps": table.steps, "key": [{"state": "hot", "text": "in use"}, {"state": "good", "text": "right answer"}, {"state": "wrong", "text": "a customer sees an error or a wrong amount"}]}


def break_it(store_class, sprint=1):
    """Everything one press of "Start the rollout" shows."""
    r = Rollout(store_class).run()
    wrong, total, rows = r.cells.count("x"), len(r.cells), list(r.table._rows.items())
    left = sum(row.get("paise") != r.truth[n] for n, row in rows)
    old = sum("amount" in row for _, row in rows)
    rewrote, report = r.slowest > 0, r.report_wrong
    ok = [wrong == 0, rewrote and r.slowest <= WAIT_MS, left == 0, old == 0 and not report]
    out = {"done": all(ok[:{1: 1, 2: 3, 3: 4}[sprint]]), "ok": all(ok),
           "title": f"{wrong:,} of {total:,} requests went wrong" if wrong else f"All {total:,} requests went right",
           "text": "Each square is one request, in the order they came in.",
           "grid": {"cells": "".join(r.cells), "label": f"{wrong} of {total} requests went wrong"},
           "example": r.example,
           "goals": {"title": "The whole change", "rows": [
               {"label": "Requests that went wrong", "value": f"{wrong:,}", "need": "none", "ok": ok[0]},
               {"label": "Longest wait for a batch", "value": _ms(r.slowest) if rewrote else "no batches yet", "need": f"at most {WAIT_MS} ms", "ok": ok[1]},
               {"label": "Rows without the exact amount", "value": f"{left:,}", "need": "none", "ok": ok[2]},
               {"label": "Rows that still have the old field", "value": f"{old:,}", "need": "none", "ok": old == 0}],
               "note": f"The table starts with {OLD_ROWS:,} old orders. The batches are simulated: a row takes {Table.ROW_MS:g} ms, and finishing a batch {Table.COMMIT_MS:g} ms."},
           "replay": replay(store_class)}
    if not wrong and not all(ok):  # no customer noticed, and the change isn't finished
        out["title"] = f"No customer noticed, but {left:,} rows still lack the exact amount" if left else f"Every row is exact, but {old:,} still have the old field"
    if not wrong and report:
        out["title"] = f"Finance's report is wrong for {_orders(report)}"
        out["text"] = "Once ready() says yes, their report reads `paise` straight from the table. These rows didn't have the right one."
    elif not wrong and sprint == 3 and not r.table.paise_only:
        out["text"] += " But ready() never said yes, so the switch stayed off."
    elif not wrong and rewrote and r.slowest > WAIT_MS:
        out["title"] = f"Customers waited {_ms(r.slowest)} for one batch"
    return out
