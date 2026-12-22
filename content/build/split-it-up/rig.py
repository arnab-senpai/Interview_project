"""The growth rig: 20,000 orders on four machines, and then a fifth machine arrives while customers keep ordering.

Runs after kit.py, in the browser (Pyodide) and in the tests. An Orders takes a list of machines, and has save(order),
find(customer) and total(). From sprint 2 it has add_machine(new). For code without it, the rig does what a hurried
team would do: it puts the new machine into self.machines and hopes. If save returns False, the app tries again later.
"""
import random
import sys

ORDERS, CUSTOMERS = 20_000, 1_000
OFFICE = "Lotus Office Lunch"  # one very big customer
SHARE, NEW_SHARE, MOVED, WAIT_MS = 0.30, 0.15, 0.25, 50


def _ms(value):
    return f"{value / 1000:.1f} s" if value >= 1000 else f"{value:.0f} ms"


def _pct(value):
    return f"{100 * value:.0f}%"


class LiveMachine(Machine):
    """A machine that customers use while parts are moving. Writes down how long it keeps them waiting."""

    visit = None  # called with a part's orders and the time that has just passed, while a part is moving
    now = 0.0  # the work of all machines together, in milliseconds

    def __init__(self, name):
        super().__init__(name)
        self.longest, self.copied, self.closed_at, self._index = 0.0, 0, {}, {}

    def _took(self, before):
        ms = self.clock - before
        self.longest = max(self.longest, ms)
        LiveMachine.now += ms
        return ms

    def read(self, part, start=0, count=1_000_000):
        before = self.clock
        orders = super().read(part, start, count)
        ms = self._took(before)
        if self.visit and self._parts.get(part):
            self.visit(self._parts[part], ms)
        return orders

    def add_all(self, orders, part):
        before = self.clock
        super().add_all(orders, part)
        self.copied += len(orders)
        ms = self._took(before)
        if self.visit and orders:
            self.visit(orders, ms)

    def close(self, part):
        super().close(part)
        self.closed_at[part] = LiveMachine.now

    def drop(self, part):
        if part in self.closed_at:  # customers of this part have been told "not now" for this long
            self.longest = max(self.longest, LiveMachine.now - self.closed_at.pop(part))
        super().drop(part)

    def find(self, customer, part=0):
        """The same answer as Machine.find, but quick enough for 1,000 customers."""
        orders = self._parts.get(part, ())
        size, index = self._index.get(part, (-1, {}))
        if size != len(orders):
            index = {}
            for o in orders:
                index.setdefault(o[0], []).append(o)
            self._index[part] = len(orders), index
        return list(index.get(customer, ()))


class Growth:
    """From four machines to five."""

    def __init__(self, store_class):
        self.rng = random.Random(4)
        self.machines = [LiveMachine(n) for n in "ABCD"]
        self.store, self.truth, self.count = store_class(self.machines), {}, 0
        self.late, self.busy = [], False
        for _ in range(ORDERS):
            who = OFFICE if self.rng.random() < 0.04 else f"c{int((CUSTOMERS - 1) * self.rng.random()):03d}"
            self.order(who)
        self.busiest = max(m.size() for m in self.machines) / self.count

    def order(self, who):
        """One customer orders. If the answer is "not now", the app asks again when the move is over."""
        self.count += 1
        order = (who, self.count, self.rng.randint(100, 900))
        self.send(order)

    def send(self, order):
        if self.store.save(order) is False:
            self.late.append(order)
        else:
            self.truth.setdefault(order[0], []).append(order)

    def visit(self, orders, ms):
        """While a part is being moved, some of its customers order. The longer it takes, the more they are."""
        if self.busy:
            return
        self.busy = True
        many = int(ms / 20 + self.rng.random()) if ms else self.rng.randint(0, 1)
        for _ in range(many):
            self.order(self.rng.choice(orders)[0])
        self.busy = False

    def grow(self):
        new, before = LiveMachine("E"), [m.size() for m in self.machines]
        everyone = [*self.machines, new]
        if hasattr(self.store, "add_machine"):
            LiveMachine.visit = lambda _, orders, ms: self.visit(orders, ms)
            try:
                self.store.add_machine(new)
            finally:
                LiveMachine.visit = None
        elif hasattr(self.store, "machines"):
            self.store.machines.append(new)
        late, self.late = self.late, []
        for order in late:
            self.send(order)
        for _ in range(300):
            self.order(f"c{int((CUSTOMERS - 1) * self.rng.random()):03d}")
        self.everyone, self.new, self.sizes_before = everyone, new, before
        return self

    def results(self):
        gone, cells, example = 0, [], None
        for who, orders in sorted(self.truth.items()):
            got = self.store.find(who)
            wrong = got != orders
            gone += sum(o not in got for o in orders) if wrong else 0
            cells.append("x" if wrong else ".")
            if wrong and not example:
                example = (who, len(orders), len(got))
        total = sum(m.size() for m in self.everyone)
        return {"cells": "".join(cells), "gone": gone, "example": example, "copied": self.new.copied,
                "new": self.new.size() / total, "wait": max(m.longest for m in self.everyone),
                "busiest": max(m.size() for m in self.everyone) / total}


def settings(store_class, choices):
    """The same store with other numbers of parts, as the table in the decision step."""
    rows = []
    for (parts,) in choices:
        g = Growth(type("Tuned", (store_class,), {"PARTS": int(parts)})).grow()
        r = g.results()
        took = sum(m.clock for m in g.everyone)
        rows.append([f"PARTS {parts:,g}", _pct(r["new"]), _pct(r["busiest"]), _ms(took)])
    return {"head": ["Setting", "Orders on the new machine", "Orders on the fullest machine", "Work to move the parts"], "rows": rows,
            "note": "With five machines, a perfect split is 20% for each. One office customer alone has 4% of all orders. "
                    "Copying an order costs 0.5 ms, and finishing the move of a part 20 ms."}


def _running_line():
    """The line of the learner's code that made the current call. judge_harness.py names that code."""
    frame = sys._getframe()
    while frame and frame.f_code.co_filename != "<your code>":
        frame = frame.f_back
    return frame.f_lineno if frame else None


class ShownMachine(Machine):
    """Tells the replay about every step of a move."""

    tell = None

    def read(self, part, start=0, count=1_000_000):
        orders = super().read(part, start, count)
        if orders and self.tell:
            self.tell(f"Read {len(orders)} from part {part} on machine {self.name}", self, part)
        return orders

    def add_all(self, orders, part):
        super().add_all(orders, part)
        if orders and self.tell:
            self.tell(f"Copy {'it' if len(orders) == 1 else 'them'} to machine {self.name}", self, part)

    def close(self, part):
        super().close(part)
        if self.tell:
            self.tell(f"Machine {self.name} takes no new orders for part {part}", self, part)

    def drop(self, part):
        super().drop(part)
        if self.tell:
            self.tell(f"Machine {self.name} deletes part {part}", self, part)


def replay(store_class):
    """Eight orders on two machines, and then a third machine."""
    small = type(store_class.__name__, (store_class,), {"PARTS": 6, "BATCH": 2})
    machines, steps = [ShownMachine("A"), ShownMachine("B")], []
    store, shown, truth = small(machines), list(machines), {}
    waiting, asked = [], [False]

    def show(say, machine=None, part=None, line=None, state="hot", who=None):
        lanes = []
        for m in shown:
            items = []
            split = hasattr(store, "home")
            for p, orders in sorted((p, orders) for p, orders in m._parts.items() if orders):
                if split:
                    items.append({"lines": [f"part {p}", *(f"{o[1]} {o[0]}" for o in orders)], "state": state if m is machine and p == part else "plain"})
                else:
                    items += [{"lines": [f"{o[1]} {o[0]}"], "state": state if o[0] == who and m is machine else "plain"} for o in orders]
            lanes.append({"title": f"Machine {m.name}", "sub": f"{m.size()} order{'' if m.size() == 1 else 's'}", "items": items})
        steps.append({"say": say, "detail": "", "line": line, "clock": 0, "lanes": lanes})

    def first(name):
        f = getattr(store_class, name, None)
        return f.__code__.co_firstlineno if f else None

    def order(number, who):
        o = (who, number, 100)
        if store.save(o) is False:
            waiting.append(o)
            return False
        truth.setdefault(who, []).append(o)
        return True

    def place(who):
        for m in shown:
            for p, orders in m._parts.items():
                if any(o[0] == who for o in orders):
                    return m, p
        return None, None

    for n, who in enumerate(["Meera", "Ravi", "Dev", "Sana", "Meera", "Arun", "Kiran", "Meera"], 1):
        order(n, who)
    show("Eight orders have come in", line=first("save"))
    m, p = place("Meera")
    show(f'Meera opens "My orders". Machine {m.name} has all of them', m, p, first("find"), "good", "Meera")
    new = ShownMachine("C")
    shown.append(new)

    def tell(say, machine, part):
        show(say, machine, part, _running_line())
        if not asked[0] and machine is new:  # somebody orders in the middle of the first move
            asked[0] = True
            who = new._parts[part][0][0]
            done = order(9, who)
            at, p = place(who)
            show(f"In this moment, {who} orders again" + ("" if done else ". The app is told to try again soon"), next((x for x in shown if any(o[1] == 9 for q in x._parts.values() for o in q)), None), p, first("save"))

    ShownMachine.tell = lambda self, say, machine, part: tell(say, machine, part)
    try:
        if hasattr(store, "add_machine"):
            show("Machine C arrives, still empty", line=first("add_machine"))
            store.add_machine(new)
        elif hasattr(store, "machines"):
            store.machines.append(new)
            show("Machine C arrives, and is added to the list")
        else:
            show("Machine C arrives. This code has no use for it")
    finally:
        ShownMachine.tell = None
    for o in waiting:
        if store.save(o) is not False:
            truth.setdefault(o[0], []).append(o)
    lost = [(who, orders, store.find(who)) for who, orders in truth.items() if store.find(who) != orders]
    for who, orders, got in lost[:2]:
        show(f'{who} opens "My orders", and sees {len(got)} of {len(orders)}', line=first("find"))
    if not lost:
        show("Every customer sees all their orders")
    return {"steps": steps, "key": [{"state": "hot", "text": "in use"}, {"state": "good", "text": "found"}]}


def break_it(store_class, sprint=1):
    """Everything one press of "Add a fifth machine" shows."""
    g = Growth(store_class).grow()
    r = g.results()
    moves = hasattr(store_class, "add_machine")
    away = r["copied"] / ORDERS if moves else r["gone"] / g.count  # without a move, that many are on the wrong machine
    ok = [g.busiest <= SHARE, r["new"] >= NEW_SHARE, away <= MOVED, r["gone"] == 0 and "x" not in r["cells"], moves and r["wait"] <= WAIT_MS]
    bad = r["cells"].count("x")
    if not ok[0]:
        title = f"One machine has {_pct(g.busiest)} of all orders"
    elif bad:
        title = f"{bad:,} of {len(r['cells']):,} customers miss orders after machine E arrived"
    elif not ok[1]:
        title = f"Machine E is there, but has only {_pct(r['new'])} of the orders"
    elif r["wait"] > WAIT_MS:
        title = f"Every order is there, but customers waited up to {_ms(r['wait'])}"
    else:
        title = "Machine E does its share, and nobody noticed the move"
    ex = r["example"]
    return {"done": ok[0] and (sprint < 2 or ok[1] and ok[2]) and (sprint < 3 or all(ok)), "ok": all(ok), "title": title,
            "text": "Each square is a customer who opens \"My orders\" at the end. Red ones don't see all of theirs.",
            "grid": {"cells": r["cells"], "label": f"{bad} of {len(r['cells'])} customers miss orders"},
            "example": {"title": "One of them", "text": f"Customer {ex[0]} has placed {ex[1]} orders, and sees {ex[2]} of them." if ex[2] <= ex[1] else f"Customer {ex[0]} has placed {ex[1]} orders, and sees {ex[2]}."} if ex else None,
            "goals": {"title": "From four machines to five", "rows": [
                {"label": "Fullest of the four machines", "value": _pct(g.busiest), "need": f"at most {_pct(SHARE)}", "ok": ok[0]},
                {"label": "Orders on the new machine", "value": _pct(r["new"]), "need": f"at least {_pct(NEW_SHARE)}", "ok": ok[1]},
                {"label": "Orders moved to get there" if moves else "Orders on the wrong machine now", "value": _pct(away), "need": f"at most {_pct(MOVED)}", "ok": ok[2]},
                {"label": "Orders that customers can't find", "value": f"{r['gone']:,}", "need": "none", "ok": ok[3]},
                {"label": "Longest wait during the move", "value": _ms(r["wait"]) if moves else "nothing moved yet", "need": f"at most {WAIT_MS} ms", "ok": ok[4]}],
                "note": f"With {ORDERS:,} orders from {CUSTOMERS:,} customers, and more coming in during the move. Copying is simulated: 0.5 ms for each order."},
            "replay": replay(store_class)}
