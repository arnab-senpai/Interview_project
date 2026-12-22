"""The change rig: twelve changes on twelve days, and four of them are bad.

Runs after kit.py, in the browser (Pyodide) and in the tests. A Rollout has start(change, now) and tick(now), and tick
runs once a minute. There's also a person on call. They look at all servers together: if more than 5% of all requests
fail for five minutes, they stop the rollout, and ten minutes later, the old version is back everywhere.
"""
import random

SERVERS, NORMAL = 40, 0.005  # half a percent of the requests always fails
ALARM, NOTICE, BY_HAND = 0.05, 5, 10
LONGEST = 150  # minutes we look at after a change
# (name, requests a minute for each server, what it does: share of errors, from which minute on; a bad time for everybody)
CHANGES = [
    ("a new text on the button", 60, None, None), ("a rule with a slow pattern", 60, (0.9, 0), None),
    ("a new kind of coupon", 40, None, None), ("more digits for prices", 60, None, (4, 16)),
    ("a check that some addresses fail", 60, (0.3, 0), None), ("a new city", 10, None, None),
    ("a list that fills the memory", 60, (0.6, 8), None), ("a new colour", 60, None, None),
    ("a faster search", 10, None, None), ("a rounding mistake", 60, (0.05, 0), None),
    ("a shorter address form", 40, None, (12, 25)), ("a new language", 10, None, None)]
OUTAGE = 0.08  # in a bad time for everybody, the payment partner fails


def _some(rng, n, p):
    """How many of n requests fail, if each fails with chance p."""
    return sum(rng.random() < p for _ in range(n))


class Day:
    """One change, from its start until it's everywhere, stopped, or the time is over."""

    def __init__(self, rollout_class, number, minutes=LONGEST):
        self.name, self.load, self.harm, self.bad_time = CHANGES[number]
        self.rng, self.fleet = random.Random(100 + number), Fleet(SERVERS)
        self.rollout, self.minutes = rollout_class(self.fleet), minutes
        self.has, self.most, self.failed, self.early, self.everywhere, self.stopped = {}, 0, 0, 0, None, None

    def look(self, now):
        """Which servers have the change now?"""
        with_it = [n for n in self.fleet.names if self.fleet.version(n) == "v2"]
        self.has = {n: self.has.get(n, now) for n in with_it}
        self.most = max(self.most, len(with_it))
        if now < 10:
            self.early = max(self.early, len(with_it))
        if len(with_it) == SERVERS and self.everywhere is None:
            self.everywhere = now
        if self.most and not with_it and self.stopped is None:
            self.stopped = now

    def minute(self, now):
        """Customers use the servers for a minute."""
        requests = errors = 0
        base = OUTAGE if self.bad_time and self.bad_time[0] <= now < self.bad_time[1] else NORMAL
        for name in self.fleet.names:
            wrong = _some(self.rng, self.load, base)
            if name in self.has and self.harm and now - self.has[name] >= self.harm[1]:
                extra = _some(self.rng, self.load - wrong, self.harm[0])
                self.failed += extra
                wrong += extra
            self.fleet.measured[name].append((now, self.load, wrong))
            requests, errors = requests + self.load, errors + wrong
        return errors / requests

    def run(self):
        self.rollout.start("v2", 0)
        self.look(0)
        high, by_hand = 0, None
        for now in range(self.minutes):
            high = high + 1 if self.minute(now) > ALARM and self.harm else 0
            if by_hand is None and high >= NOTICE:
                by_hand = now
            if by_hand is None:
                self.rollout.tick(now + 1)
            elif now == by_hand + BY_HAND:
                for name in self.fleet.names:
                    self.fleet.install(name, "v1")
            self.look(now + 1)
            if self.stopped or self.everywhere is not None and (not self.harm or now > self.everywhere + 60):
                break
        return self


def settings(rollout_class, choices):
    """The same rollout with other waits, as the table in the decision step."""
    rows = []
    for (wait,) in choices:
        tuned = type("Tuned", (rollout_class,), {"WAIT": wait})
        days = [Day(tuned, n, 400).run() for n in range(len(CHANGES))]
        bad = [d for d in days if d.harm]
        good = [d.everywhere for d in days if not d.harm and d.everywhere is not None]
        rows.append([f"WAIT {wait:g} min", f"{max(d.most for d in bad)} of {SERVERS}", f"{sum(d.failed for d in bad):,}", f"{max(good, default=0)} min"])
    return {"head": ["Setting", "Servers with a bad change, at most", "Requests that failed because of it", "Slowest good change"], "rows": rows,
            "note": "One of the bad changes does harm only after eight minutes. The slowest good change comes on a quiet night, when there are few requests to judge by."}


def replay(rollout_class):
    """The change with the slow pattern, minute by minute."""
    day = Day(rollout_class, 6 if hasattr(rollout_class, "judge") else 1)
    steps, last = [], None

    def line_of(name):
        f = getattr(rollout_class, name, None)
        return f.__code__.co_firstlineno if f else None

    def show(now, say, name):
        groups = {"with the change": day.has, "with the old version": [n for n in day.fleet.names if n not in day.has]}
        lanes = []
        for title, names in groups.items():
            h = day.fleet.health(list(names), max(0, now - 1))
            sick = h.rate > 0.1
            shown = list(names)[:6]
            items = [{"lines": [n.replace("server ", "no. ")], "state": ("wrong" if sick else "hot") if title == "with the change" else "good"} for n in shown]
            if len(names) > 6:
                items.append({"lines": [f"and {len(names) - 6} more"], "state": "plain"})
            lanes.append({"title": f"{len(names)} servers" if len(names) != 1 else "1 server", "sub": title, "items": items})
        total = day.fleet.health(day.fleet.names, max(0, now - 1))
        lanes.append({"title": "Failed", "sub": "of all requests", "items": [{"lines": [f"{100 * total.rate:.0f}%"], "state": "wrong" if total.rate > ALARM else "plain"}]})
        steps.append({"say": say, "detail": "", "line": line_of(name), "clock": 0, "lanes": lanes})

    day.rollout.start("v2", 0)
    day.look(0)
    show(0, f"Minute 0. The change starts: {day.name}", "start")
    last = len(day.has)
    high, by_hand = 0, None
    for now in range(60):
        rate = day.minute(now)
        high = high + 1 if rate > ALARM else 0
        if by_hand is None:
            day.rollout.tick(now + 1)
        elif now == by_hand + BY_HAND:
            for name in day.fleet.names:
                day.fleet.install(name, "v1")
        if now == 0:
            show(1, f"Minute 1. {100 * rate:.0f}% of all requests fail" if rate > 0.02 else "Minute 1. All is well", "tick")
        if by_hand is None and high >= NOTICE:
            by_hand = now
            show(now, f"Minute {now + 1}. The person on call has seen the alarm, and begins to put the old version back by hand", "tick")
        day.look(now + 1)
        if len(day.has) != last:
            more = len(day.has) > last
            last = len(day.has)
            say = f"Minute {now + 1}. The next wave" if more else f"Minute {now + 1}. The old version is back"
            if not more and by_hand is None:
                say += ". Your code has stopped the change"
            show(now + 1, say, "install_wave" if more else "undo")
        if day.stopped:
            day.minute(now + 1)
            show(now + 2, f"Minute {now + 2}. At most {day.most} of {SERVERS} servers had the change, and {day.failed:,} requests failed", "tick")
            break
    return {"steps": steps, "key": [{"state": "hot", "text": "with the change"}, {"state": "wrong", "text": "many requests fail"}, {"state": "good", "text": "old version"}]}


def break_it(rollout_class, sprint=1):
    """Everything one press of "Make twelve changes" shows."""
    days = [Day(rollout_class, n).run() for n in range(len(CHANGES))]
    bad, good = [d for d in days if d.harm], [d for d in days if not d.harm]
    early = max(d.early for d in days)
    spread = [d for d in bad if d.most == SERVERS]
    for_nothing = [d for d in good if d.everywhere is None]
    slowest = max((d.everywhere for d in good if d.everywhere is not None), default=None)
    failed = sum(d.failed for d in bad)
    ok = [early <= 1, not spread, failed <= 3000, not for_nothing, slowest is not None and slowest <= 60]
    cells = "".join("x" if d in spread or d in for_nothing or d.early > 1 else "." for d in days)
    if not ok[0]:
        title = f"A change is on {early} servers within ten minutes"
    elif not ok[1]:
        title = f"{len(spread)} of {len(bad)} bad changes went to all servers"
    elif not ok[2]:
        title = f"{failed:,} requests failed because of bad changes"
    elif not ok[3]:
        title = f"{len(for_nothing)} of {len(good)} good changes were stopped for nothing"
    elif not ok[4]:
        title = "Good changes take too long" if slowest is not None else "No good change gets through"
    else:
        title = "Twelve changes, and customers hardly noticed the bad ones"
    text = None
    if not ok[0] or spread:
        d = spread[0] if spread else bad[0]
        text = f"\"{d.name[0].upper() + d.name[1:]}\" was on {d.most} servers, and {d.failed:,} requests failed."
    elif for_nothing:
        d = for_nothing[0]
        after = f"was stopped after {d.stopped} minutes" if d.stopped else "never got to all servers"
        text = f"\"{d.name[0].upper() + d.name[1:]}\" {after}, and there was nothing wrong with it."
    return {"done": {1: ok[0], 2: all(ok[:3])}.get(sprint, all(ok)), "ok": all(ok), "title": title,
            "text": "Each square is a change. For a red one, too many servers had it too early, a bad one went everywhere, or a good one was stopped.",
            "grid": {"cells": cells, "label": f"{cells.count('x')} of {len(days)} changes went wrong"},
            "example": {"title": "One of them", "text": text} if text else None,
            "goals": {"title": "How safe your changes are", "rows": [
                {"label": "Servers with a change in the first 10 minutes", "value": f"{early} of {SERVERS}", "need": f"1 of {SERVERS}", "ok": ok[0]},
                {"label": "Bad changes that went everywhere", "value": f"{len(spread)} of {len(bad)}", "need": "none", "ok": ok[1]},
                {"label": "Requests that failed because of them", "value": f"{failed:,}", "need": "3,000 or less", "ok": ok[2]},
                {"label": "Good changes stopped for nothing", "value": f"{len(for_nothing)} of {len(good)}", "need": "none", "ok": ok[3]},
                {"label": "Slowest good change", "value": "never done" if slowest is None else f"{slowest} min", "need": "within 60 min", "ok": ok[4]}],
                "note": f"Four of the twelve changes are bad. Two of the good ones come while the payment partner has a problem, and three on quiet nights. "
                        f"If more than {100 * ALARM:.0f}% of all requests fail for {NOTICE} minutes, a person stops the change, and needs {BY_HAND} minutes to put the old version back."},
            "replay": replay(rollout_class)}
