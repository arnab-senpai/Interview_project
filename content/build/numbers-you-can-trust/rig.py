"""The revenue rig: 30 days with about 12,000 sales. Most arrive at once, some hours later, a few after days.

Runs after kit.py, in the browser (Pyodide) and in the tests. A Report takes a rule, and has add(sale), is_final(day) and
show(day). From sprint 3 it has start_rebuild(rule), rebuild_step(log) and changes. Finance looks at it every hour. On
day 20, the rule for tips changes. For code without a rebuild, the rig changes `rule`, as a team would do that
deploys a new version and hopes.
"""
import random

DAYS, SALES_A_DAY, RULE_DAY = 30, 400, 20
LOOK_AT = 6  # finance wants the number of yesterday at 6 am
MISSING = 1.0  # percent of the revenue that a final number may lack
HOURS = [12, 8, 5, 5, 5, 5, 5] + [5, 6, 10, 14, 22, 40, 40, 20, 10, 10, 14, 30, 60, 80, 70, 40, 14]  # how busy each hour of the day is


def _sales():
    """All sales as (true time, Sale), in the order in which they arrive."""
    rng, sales = random.Random(11), []
    for day in range(DAYS):
        for hour in rng.choices(range(24), HOURS, k=SALES_A_DAY):
            at, kind = day * 24 + hour + rng.random(), rng.random()
            if kind < 0.90:
                delay = rng.uniform(0.01, 0.1)  # at once
            elif kind < 0.985:
                delay = rng.uniform(0.1, 2.4)  # no signal in the basement
            elif kind < 0.996:
                delay = rng.uniform(2.5, 8)  # the battery was empty
            else:
                delay = rng.uniform(12, 60)  # the phone was off for the weekend
            amount = rng.randint(150, 900)
            clock = at + (rng.uniform(20, 50) if rng.random() < 0.002 else 0)  # a phone whose clock is ahead
            sales.append((at, Sale(0, clock, at + delay, amount, rng.choice((0, 0, 20, 30, 50)))))
    sales.sort(key=lambda s: s[1].arrived)
    return [(at, sale._replace(number=n)) for n, (at, sale) in enumerate(sales, 1)]


def _truth(sales, rule):
    totals = {}
    for at, sale in sales:
        totals[day_of(at)] = totals.get(day_of(at), 0) + rule(sale)
    return totals


class Month:
    """Thirty days, and a finance team that looks at the report every hour."""

    def __init__(self, report_class, rule_day=RULE_DAY):
        self.report, self.log, self.sales = report_class(with_tips), Log(), _sales()
        self.seen, self.first, self.silent, self.half = {}, {}, {}, 0
        self.before, self.rule_day, self.told = {}, rule_day, {}

    def all_of(self, day):
        """The total of a day together with what came late."""
        return self.report.show(day) + getattr(self.report, "late", {}).get(day, 0)

    def look(self, now):
        report = self.report
        told = {(day, new) for day, _, new in getattr(report, "changes", ())}
        for day in range(1, min(DAYS, day_of(now)) + 1):
            if not report.is_final(day):
                if day in self.seen:
                    self.silent.setdefault(day, (self.seen[day], None, now))
                continue
            value = report.show(day)
            self.first.setdefault(day, now)
            self.told.setdefault(day, value)
            if day in self.seen and value != self.seen[day] and (day, value) not in told:
                self.silent.setdefault(day, (self.seen[day], value, now))
            self.seen[day] = value

    def run(self):
        hour, changed = 0, False
        for at, sale in self.sales:
            while hour <= sale.arrived:
                if hour == (self.rule_day - 1) * 24 + 10 and not changed:
                    changed = True
                    self.before = {day: self.all_of(day) for day in range(1, self.rule_day - 3)}
                    if hasattr(self.report, "start_rebuild"):
                        self.report.start_rebuild(without_tips)
                    else:
                        self.report.rule = without_tips
                if getattr(self.report, "next", None) is not None:
                    for _ in range(4):
                        if self.report.next is not None:
                            self.report.rebuild_step(self.log)
                self.look(hour)
                hour += 1
            self.log.sales.append(sale)
            self.report.add(sale)
        self.look(hour)
        return self

    def results(self):
        old, new = _truth(self.sales, with_tips), _truth(self.sales, without_tips)
        wrong = [d for d, value in self.before.items() if value != old[d]]
        after = [d for d in range(1, DAYS - 3) if self.all_of(d) != new[d]]
        slow = [d for d in range(1, DAYS) if self.first.get(d, 1e9) > end_of(d) + LOOK_AT]
        early = [d for d in self.before if d in self.told]
        missing = 100 * sum(abs(old[d] - self.told[d]) for d in early) / max(1, sum(old[d] for d in early))
        return {"missing": missing, "wrong": wrong, "silent": self.silent, "slow": slow, "after": after, "old": old, "new": new}


def settings(report_class, choices):
    """The same report with other waiting times, as the table in the decision step."""
    rows = []
    for (wait,) in choices:
        m = Month(type("Tuned", (report_class,), {"WAIT": wait}), rule_day=99).run()
        done = sorted(m.first[d] - end_of(d) for d in range(1, DAYS) if d in m.first)
        late, total = sum(m.report.late.values()), sum(m.report.totals.values())
        clock = done[len(done) // 2]
        rows.append([f"WAIT {wait:g} h", f"{clock} hours after midnight" if clock != 1 else "1 hour after midnight", f"{100 * late / (late + total):.2f}%", str(len(m.report.late))])
    return {"head": ["Setting", "A day is usually final", "Revenue that came too late", "Days with something late"], "rows": rows,
            "note": f"{DAYS} days with {SALES_A_DAY} sales each. Finance looks every hour. The report needs a newer sale to know that time has passed, and few people order at night."}


def replay(report_class):
    """Six sales around midnight. One comes late, one has a wrong clock, and one is very late."""
    small = type(report_class.__name__, (report_class,), {"WAIT": 1})
    report, steps, seen, log = small(with_tips), [], {}, Log()

    def line(name):
        f = getattr(report_class, name, None)
        return f.__code__.co_firstlineno if f else None

    def clock(t):
        hour, minute = divmod(round(t * 60), 60)
        return f"day {day_of(t)}, {hour % 24}:{minute:02d}"

    def show(say, method=None, sale=None):
        items = [{"lines": [f"no. {s.number}: {s.amount}", f"paid {clock(s.at)}"], "state": "hot" if s is sale else "plain"} for s in log.sales]
        lanes = [{"title": "Sales", "sub": "as they arrived", "items": items}]
        for day in (1, 2, 3, 4):
            if not report.totals.get(day) and day not in getattr(report, "late", {}):
                continue
            final, value = report.is_final(day), report.show(day)
            told = any(d == day and new == value for d, _, new in getattr(report, "changes", ()))
            changed = day in seen and seen[day] != value and not told
            cards = [{"lines": [str(value), "final" if final else "so far"], "state": "wrong" if changed or day == 4 else "good" if final else "plain"}]
            if getattr(report, "late", {}).get(day):
                cards.append({"lines": [f"+ {report.late[day]}", "came late"], "state": "risk"})
            lanes.append({"title": f"Day {day}", "sub": "revenue", "items": cards})
            if final:
                seen.setdefault(day, value)
        steps.append({"say": say, "detail": "", "line": line(method) if method else None, "clock": 0, "lanes": lanes})

    truth = [(22.0, 22.0, 22.1, 400, ""), (23.5, 23.5, 23.6, 300, ""), (23.8, 23.8, 24.3, 250, ". It was paid before midnight, and there was no signal"),
             (24.5, 72.5, 24.6, 200, ". The clock of this phone is two days ahead"), (25.5, 25.5, 25.6, 350, ""), (23.2, 23.2, 26.4, 500, ". The phone's battery was empty for three hours")]
    for n, (at, phone, arrived, amount, why) in enumerate(truth, 1):
        sale = Sale(n, phone, arrived, amount, 50 if n == 1 else 0)
        log.sales.append(sale)
        report.add(sale)
        show(f"It's {clock(arrived)}, and no. {n} arrives{why}", "add", sale)
    late = getattr(report, "late", {}).get(1, 0)
    total = report.show(1)
    if total + late != 1450:
        say = f"Customers paid 1,450 on day 1, and the report says {total}"
    elif seen.get(1) not in (None, total):
        say = f"The report said that {seen[1]} is final for day 1. Now it says {total}"
    else:
        say = "Day 1 is 950, and everybody can see that 500 came later" if late == 500 else f"Day 1 is {total}"
    show(say, "show")
    if hasattr(report, "start_rebuild"):
        report.start_rebuild(without_tips)
        if report.next is not None:
            report.next.WAIT = 1
        show("Finance has a new rule: tips don't count. A second report starts, and the old one can still be used", "start_rebuild")
        for _ in range(9):
            if report.next is not None:
                report.rebuild_step(log)
        told = [c for c in report.changes if c[0] == 1]
        if told:
            say = f"The second report has taken over. It has written down that day 1 went from {told[0][1]} to {told[0][2]}"
        else:
            say = f"Day 1 had a tip of 50. The report says {report.show(1)}, and nothing about a change"
        show(say, "switch")
    return {"steps": steps, "key": [{"state": "good", "text": "final"}, {"state": "risk", "text": "came late"}, {"state": "wrong", "text": "a final number has changed, or a day that hasn't come yet"}]}


def break_it(report_class, sprint=1):
    """Everything one press of "Run 30 days" shows."""
    m = Month(report_class).run()
    r = m.results()
    ok = [not r["wrong"], not r["silent"], r["missing"] <= MISSING, not r["slow"], not r["after"]]
    checked, days = len(m.before), DAYS - 4
    bad = set(r["wrong"]) | set(r["silent"]) | set(r["slow"]) | set(r["after"])
    cells = "".join("x" if d in bad else "." for d in range(1, DAYS + 1))
    if r["wrong"]:
        title = f"{len(r['wrong'])} of {checked} days have a wrong total"
    elif r["silent"]:
        title = f"The final number of {len(r['silent'])} days changed, and nobody was told"
    elif not ok[2]:
        title = f"The final numbers lack {r['missing']:.1f}% of the revenue"
    elif r["slow"]:
        title = f"{len(r['slow'])} days weren't ready at {LOOK_AT} am"
    elif r["after"]:
        title = f"{len(r['after'])} of {days} days are wrong after the rule has changed"
    else:
        title = "30 days, and finance can trust every number"
    text = None
    if r["wrong"]:
        d = r["wrong"][0]
        text = f"On day {d}, customers paid {r['old'][d]:,} rupees. The report says {m.before[d]:,}."
    elif r["silent"]:
        d, (was, now, at) = next(iter(r["silent"].items()))
        text = f"Day {d} was final with {was:,} rupees. On day {day_of(at)} at {at % 24}:00, " + (f"it said {now:,}." if now is not None else "it wasn't final any more.")
    elif r["after"]:
        d = r["after"][0]
        text = f"By the new rule, day {d} has {r['new'][d]:,} rupees. The report says {m.all_of(d):,}."
    return {"done": {1: ok[0], 2: all(ok[:4])}.get(sprint, all(ok)), "ok": all(ok), "title": title,
            "text": "Each square is a day. A red one has a wrong total, changed without a word, or was ready too late.",
            "grid": {"cells": cells, "label": f"{len(bad)} of {DAYS} days went wrong"},
            "example": {"title": "One of them", "text": text} if text else None,
            "goals": {"title": "What finance can rely on", "rows": [
                {"label": f"Wrong totals, days 1 to {checked}", "value": str(len(r["wrong"])), "need": "none", "ok": ok[0]},
                {"label": "Final numbers that changed silently", "value": str(len(r["silent"])), "need": "none", "ok": ok[1]},
                {"label": "Revenue missing when a day became final", "value": f"{r['missing']:.2f}%", "need": f"{MISSING:g}% or less", "ok": ok[2]},
                {"label": f"Days that weren't final at {LOOK_AT} am", "value": str(len(r["slow"])), "need": "none", "ok": ok[3]},
                {"label": "Wrong totals after the new rule", "value": f"{len(r['after'])} of {days}", "need": "none", "ok": ok[4]}],
                "note": f"About {DAYS * SALES_A_DAY:,} sales. On day {RULE_DAY} at 10 am, finance decides that tips don't count as revenue, also for the days before. "
                        "What came late counts for a total, if it's listed."},
            "replay": replay(report_class)}
