---
id: lld-movie-booking
title: "LLD problem: movie ticket booking with seat holds"
track: lld
kind: problem
format: lesson
minutes: 90
summary: "Shows, seats and a two-step booking, built up from a version where two people pay for one seat: hold the seats for a few minutes, then confirm after payment. All-or-nothing holds under one lock per show, lazy expiry with an injectable clock, and a test where 50 threads fight over the same seats. Python in the lesson; Java and the database version in the Interview notes."
language: java
javaReason: "Two people booking the same seat is a locking question. Java's ReentrantLock per show, ConcurrentHashMap of shows and real parallel threads let you show the race and its fix precisely. The Python version follows and is a fine answer in a Python round."
sources:
  - { title: "Java SE 21 API, java.util.concurrent.locks.ReentrantLock", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/locks/ReentrantLock.html" }
  - { title: "PostgreSQL docs, SELECT ... FOR UPDATE (row-level locks)", url: "https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE" }
  - { title: "Redis docs, SET with NX and PX (a lock with expiry)", url: "https://redis.io/docs/latest/commands/set/" }
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design the booking core of a movie ticket app. Users pick a show and seats, then pay. While they pay, the seats are held for them; if they don't pay in time, the seats go back. Two users must never get the same seat."

This is the classic concurrency problem dressed as a product. Week 3's parking lot had one gate taking one spot. Here, one user takes **several** seats at once, and keeps them for **minutes** while they pay. Both details change the design. Give it 75 minutes with the template first.

## Step 1: requirements, as a conversation

- **You:** Is a seat the same across shows? Row C seat 7 at 6 pm and at 9 pm?
- **Interviewer:** Separate. Each show has its own seat map.
- **You:** Can a user take several seats at once?
- **Interviewer:** One to ten, in one show.
- **You:** If one of four seats is gone, do they get the other three?
- **Interviewer:** No. All or nothing: friends want to sit together.
- **You:** How long is a seat held while they pay?
- **Interviewer:** Ten minutes. After that it's free for others.
- **You:** Who handles payment?
- **Interviewer:** A gateway that answers yes or no. Out of scope.
- **You:** Prices?
- **Interviewer:** By seat type and show time. Assume a function.
- **You:** Cancellations, refunds, offers, waitlists?
- **Interviewer:** Mention them; don't build them.

Agreed, written at the top of the file:

- Each show has its own seat map. A user holds 1 to 10 seats in one show, **all or nothing**.
- A hold lasts 10 minutes. Confirming after payment turns it into a booking; after expiry the seats are free.
- Two users racing for overlapping seats: each seat goes to exactly one of them, and nobody ends up with half a hold.
- Pricing is a function of the seats (a Strategy). Payment, cancellations, offers and waitlists are out of scope.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| movie, screen | named in `Show`, no class needed here | no rules of their own in this problem |
| show | class `Show` (id, its seat map, a lock) | the unit that seats belong to, and the unit we lock |
| seat in a show | class `SeatSlot` (state, hold id, expiry) | its state changes |
| seat state | enum `SeatState` (AVAILABLE, HELD, BOOKED) | a fixed set of values |
| hold | class `Hold` (id, show, user, seats, expires at) | what the user carries to the payment page |
| booking | the result of `confirm` (here, the amount) | a record |
| booking service | class `BookingService` (`hold`, `confirm`, clock, pricing) | owns the rules |
| price rule | a function or `PricingStrategy` | stated to vary |

## Version 1: check, pay, book

The first version checks that the seats are free, takes payment, and marks them booked:

```python
from typing import Callable

def book_v1(seats: dict[str, str | None], wanted: list[str], user: str, pay: Callable[[], bool]) -> bool:
    if any(seats[s] is not None for s in wanted):
        return False
    if not pay():                              # takes 30 seconds to 5 minutes
        return False
    for s in wanted:
        seats[s] = user
    return True

hall = {"C7": None, "C8": None}
assert book_v1(hall, ["C7", "C8"], "asha", pay=lambda: True) and hall["C7"] == "asha"
```

For one user at a time it works. Now two users, slowed down. Both look at C7 while the other is still paying:

```python
hall = {"C7": None}
asha_sees_free = hall["C7"] is None            # Asha checks, then goes to pay
ravi_sees_free = hall["C7"] is None            # Ravi checks while Asha is paying
hall["C7"] = "asha"                            # Asha's payment succeeds
hall["C7"] = "ravi"                            # so does Ravi's: he overwrites her
assert asha_sees_free and ravi_sees_free and hall["C7"] == "ravi"   # two people paid for one seat
```

This is check-then-act again, from this week's concurrency lesson, but with a gap of **minutes** between the check and the act, because payment sits in between. A lock can't cover that: holding a lock for five minutes would freeze the whole show.

## Change request 1: hold the seats while the user pays

:::think
You can't hold a lock during payment. What could you write down **quickly**, before payment starts, that tells everyone else "these seats are taken for now"? What happens if the user closes the app and never pays?
:::

Split booking into two short steps:

1. **Hold:** check the seats and mark them HELD for this user, with an expiry time. This is quick, so it can run under a lock.
2. **Confirm:** after payment, check the hold is still valid and mark the seats BOOKED. Also quick, also under the lock.

Payment happens between the two steps, **outside** any lock. During those minutes the seats aren't locked; they are **marked**. Anyone else who looks sees "held" and moves on.

A real-world picture: a restaurant holds your table for 15 minutes after your booking time. The table isn't chained to you, but the host won't give it to anyone else until the time is up. After that, it's anyone's.

## Change request 2: four friends, all or nothing

Asha wants C3 and C4. Ravi wants C4 and C5. If the code holds seats one by one and stops at the first taken seat, it can leave a half-hold behind:

```python
def hold_one_by_one(seats: dict[str, str | None], wanted: list[str], holder: str) -> None:
    for s in wanted:
        if seats[s] is not None:
            raise ValueError(f"{s} is taken")
        seats[s] = holder                      # taken before we know the rest are free

row = {"C3": None, "C4": None, "C5": "ravi"}
try:
    hold_one_by_one(row, ["C3", "C4", "C5"], "asha")
except ValueError:
    pass
assert row["C3"] == "asha" and row["C4"] == "asha"   # Asha got no hold, but C3 and C4 are blocked
```

The fix is in two phases: **check every seat first, then take them all**, with nobody able to step in between. One lock per show does it. Different shows never wait for each other, and a single show has few people booking at the same second, so one lock per show is plenty.

Step through two overlapping holds:

```scene
seat-hold-race
```

## Change request 3: expiry, without a timer per hold

Ten thousand holds a minute on a busy Friday would mean ten thousand timers. Instead, use **lazy expiry**: a seat whose hold expired counts as free whenever anyone looks at it. Nothing has to wake up at the expiry time. `confirm` checks the expiry too, so a user who pays after their hold ran out (and whose seats someone else took) is refused. The clock is passed in, so tests move time by hand.

## Step 6: reference code, with the race test

One lock per show; `hold` checks every seat, then takes them all; `confirm` re-checks the hold before booking. The test at the end sends 50 threads after overlapping pairs of seats.

```python
import itertools
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

class SeatState(Enum):
    AVAILABLE = "available"
    HELD = "held"
    BOOKED = "booked"

class SeatUnavailable(Exception):
    pass

@dataclass
class SeatSlot:
    state: SeatState = SeatState.AVAILABLE
    hold_id: str | None = None
    expires_at: float = 0.0

@dataclass
class Show:
    id: str
    seats: dict[str, SeatSlot]
    lock: threading.Lock = field(default_factory=threading.Lock)

@dataclass(frozen=True)
class Hold:
    id: str
    show_id: str
    user: str
    seats: tuple[str, ...]
    expires_at: float

class BookingService:
    def __init__(self, clock: Callable[[], float], price: Callable[[list[str]], int], hold_seconds: float = 600) -> None:
        self.shows: dict[str, Show] = {}
        self.holds: dict[str, Hold] = {}
        self.clock, self.price, self.hold_seconds = clock, price, hold_seconds
        self._ids = itertools.count(1)
        self._holds_lock = threading.Lock()

    def _free(self, s: SeatSlot, now: float) -> bool:
        return s.state is SeatState.AVAILABLE or (s.state is SeatState.HELD and s.expires_at <= now)

    def hold(self, show_id: str, user: str, seat_ids: list[str]) -> Hold:
        if not 1 <= len(seat_ids) <= 10:
            raise ValueError("1 to 10 seats")
        show = self.shows[show_id]
        with show.lock:
            now = self.clock()
            for sid in seat_ids:
                if not self._free(show.seats[sid], now):
                    raise SeatUnavailable(sid)
            h = Hold(f"H{next(self._ids)}", show_id, user, tuple(seat_ids), now + self.hold_seconds)
            for sid in seat_ids:
                show.seats[sid] = SeatSlot(SeatState.HELD, h.id, h.expires_at)
        with self._holds_lock:
            self.holds[h.id] = h
        return h

    def confirm(self, hold_id: str, payment_ok: bool) -> int:
        with self._holds_lock:
            h = self.holds.pop(hold_id, None)
        if h is None:
            raise SeatUnavailable("unknown or used hold")
        show = self.shows[h.show_id]
        with show.lock:
            now = self.clock()
            if any(show.seats[s].hold_id != h.id or show.seats[s].state is not SeatState.HELD
                   or show.seats[s].expires_at <= now for s in h.seats):
                raise SeatUnavailable("hold expired")
            new_state = SeatState.BOOKED if payment_ok else SeatState.AVAILABLE
            for s in h.seats:
                show.seats[s] = SeatSlot(new_state, h.id if payment_ok else None)
        if not payment_ok:
            raise SeatUnavailable("payment failed")
        return self.price(list(h.seats))

now = [0.0]
svc = BookingService(lambda: now[0], price=lambda seats: 25_000 * len(seats))
svc.shows["S1"] = Show("S1", {f"C{n}": SeatSlot() for n in range(1, 11)})

results: list[Hold | None] = []
results_lock = threading.Lock()
go = threading.Event()
def try_hold(user: int) -> None:
    go.wait()
    a = 1 + user % 9
    try:
        h = svc.hold("S1", f"u{user}", [f"C{a}", f"C{a + 1}"])
    except SeatUnavailable:
        h = None
    with results_lock:
        results.append(h)

threads = [threading.Thread(target=try_hold, args=(u,)) for u in range(50)]
for t in threads: t.start()
go.set()
for t in threads: t.join()
held = [s for h in results if h for s in h.seats]
assert held and len(held) == len(set(held))          # no seat held twice

now[0] += 600                                         # every hold so far has expired
late = svc.hold("S1", "ben", ["C1", "C2"])            # expired seats are free again
assert svc.confirm(late.id, payment_ok=True) == 50_000
try:
    svc.confirm(late.id, payment_ok=True)
    raise AssertionError("a hold confirms once")
except SeatUnavailable:
    pass
```


## Mistakes reviewers see

- **Booking in one step with payment inside.** Either two people pay for one seat, or a lock is held for minutes.
- **Holding seats one by one,** leaving half-holds behind when a later seat is taken.
- **One lock for the whole cinema,** or worse, the whole app. Lock per show; shows don't share seats.
- **A timer thread per hold.** Lazy expiry needs none.
- **`confirm` that doesn't re-check the hold.** An expired hold whose seats were re-sold must not book them a second time.
- **"I'd use a database transaction"** without saying what the transaction checks. Name the rule: update only seats that are free or expired, and check that the count of updated rows matches.

:::qa
? Why not lock each seat instead of the whole show?
You could, and holds on different seats would run in parallel. But a hold of four seats then needs four locks taken in one fixed order (sorted seat ids) to avoid deadlock, and must release the ones it got if a later seat is taken. Lock per show is simpler, and one show rarely sees enough traffic for it to matter. Say both, and pick the simpler.
? What if payment succeeds just after the hold expired?
State a rule. Common choices: extend the hold once when the user reaches the payment page, or accept a late payment if the seats are still free and refund it otherwise. What you must not do is book seats someone else now holds.
? Does a lock in my service work with ten servers?
No. Each server has its own lock. The rule moves into the database: one `UPDATE ... WHERE state is free or expired`, in a transaction, checking that the number of updated rows equals the number of seats. The conditional update **is** the lock. The Interview notes show it.
? Why keep holds in a separate dictionary from seats?
`confirm` gets a hold id from the payment page and needs to find its show and seats quickly. Removing the hold from that dictionary as the first step also makes a second confirm of the same hold fail fast.
? Where does Java fit, since this week is Java?
The Interview notes have the same design in Java with `ReentrantLock` per show and `ConcurrentHashMap` for shows and holds, and a 50-thread race. If your round is in Java, that is your answer; the shape is identical.
:::

:::exercise Let the user cancel a hold
A user changes their mind on the payment page. Write `release(svc, hold_id)`: their seats become available at once, the hold can't be confirmed afterwards, and an unknown or used hold raises `SeatUnavailable`.
--- starter python
```python
def release(svc: BookingService, hold_id: str) -> None:
    ...   # your code
```
--- examples
```python
def _cinema():
    """A show with seats D1 to D3, and a clock the test can move."""
    clock = [0.0]
    s = BookingService(lambda: clock[0], price=lambda seats: 100 * len(seats))
    s.shows["S"] = Show("S", {f"D{n}": SeatSlot() for n in (1, 2, 3)})
    return s, clock

def test_seats_are_free_at_once():
    """Another customer can hold the seats right after the release"""
    s, _ = _cinema()
    h = s.hold("S", "dev", ["D1", "D2"])
    release(s, h.id)
    assert s.hold("S", "esha", ["D1", "D2"]).user == "esha"
```
--- tests
```python
def _refused(why, action):
    try:
        action()
    except SeatUnavailable:
        return
    raise AssertionError(f"this should raise SeatUnavailable: {why}")

def test_a_released_hold_cannot_be_confirmed():
    """A released hold cannot be paid for, or released again"""
    s, _ = _cinema()
    h = s.hold("S", "dev", ["D1"])
    release(s, h.id)
    _refused("confirming a released hold", lambda: s.confirm(h.id, payment_ok=True))
    _refused("releasing it a second time", lambda: release(s, h.id))
    _refused("an id nobody has", lambda: release(s, "H-none"))

def test_someone_elses_seats_stay():
    """An old hold that ran out must not free seats that another customer holds now"""
    s, clock = _cinema()
    old = s.hold("S", "dev", ["D1", "D2"])
    clock[0] += 600
    new = s.hold("S", "esha", ["D2", "D3"])
    release(s, old.id)
    _refused("D2 is held by esha", lambda: s.hold("S", "ravi", ["D2"]))
    assert s.confirm(new.id, payment_ok=True) == 200, "esha's hold must still work"

def test_booked_seats_stay_booked():
    """Releasing a hold that was already paid for is refused, and its seats stay booked"""
    s, _ = _cinema()
    h = s.hold("S", "dev", ["D1"])
    s.confirm(h.id, payment_ok=True)
    _refused("the hold was already used", lambda: release(s, h.id))
    assert s.shows["S"].seats["D1"].state is SeatState.BOOKED, "D1 was paid for and must stay BOOKED"
```
--- checks
unchanged BookingService
--- hint
Pop the hold under `_holds_lock`, as `confirm` does. Then, under the show's lock, free only the seats that still carry this hold's id: if it already expired and someone else holds them, leave them alone.
--- answer
```python
def release(svc: BookingService, hold_id: str) -> None:
    with svc._holds_lock:
        h = svc.holds.pop(hold_id, None)
    if h is None:
        raise SeatUnavailable("unknown or used hold")
    show = svc.shows[h.show_id]
    with show.lock:
        for s in h.seats:
            if show.seats[s].hold_id == h.id and show.seats[s].state is SeatState.HELD:
                show.seats[s] = SeatSlot()             # back to AVAILABLE

svc.shows["S2"] = Show("S2", {"D1": SeatSlot(), "D2": SeatSlot()})
changed_mind = svc.hold("S2", "dev", ["D1", "D2"])
release(svc, changed_mind.id)
assert svc.hold("S2", "esha", ["D1"]).seats == ("D1",)   # free at once, no waiting for expiry
try:
    svc.confirm(changed_mind.id, payment_ok=True)
    raise AssertionError("a released hold cannot be confirmed")
except SeatUnavailable:
    pass
```
:::

:::exercise A new domain: meeting rooms
An office books meeting rooms by the hour. A booking takes a room for one or more consecutive hours, all or nothing, and two people must never get the same room-hour. Write `RoomBook.book(room, start, hours, person)` that returns `True` or `False`, with one lock per room. A booking for 0 hours, or for a room that does not exist, returns `False`.
--- starter python
```python
class RoomBook:
    def __init__(self, rooms: list[str]) -> None:
        ...   # your code

    def book(self, room: str, start: int, hours: int, person: str) -> bool:
        ...   # your code
```
--- examples
```python
def test_overlap_is_refused():
    """10:00 to 12:00 is taken, so 11:00 to 13:00 is refused"""
    b = RoomBook(["Kaveri", "Ganga"])
    assert b.book("Kaveri", 10, 2, "asha") is True
    assert b.book("Kaveri", 11, 2, "ravi") is False
```
--- tests
```python
def test_a_refused_booking_takes_nothing():
    """A refused booking leaves its free hours free"""
    b = RoomBook(["Kaveri"])
    b.book("Kaveri", 10, 2, "asha")
    b.book("Kaveri", 9, 2, "ravi")
    assert b.book("Kaveri", 9, 1, "chen") is True, "9:00 is still free: ravi's refused booking must not keep it"

def test_back_to_back_is_fine():
    """A booking may start the hour another one ends"""
    b = RoomBook(["Kaveri"])
    b.book("Kaveri", 10, 2, "asha")
    assert b.book("Kaveri", 12, 1, "ravi") is True, "10:00 to 12:00 ends at 12:00, so 12:00 is free"

def test_rooms_do_not_share_hours():
    """The same hour in another room is free"""
    b = RoomBook(["Kaveri", "Ganga"])
    b.book("Kaveri", 10, 1, "asha")
    assert b.book("Ganga", 10, 1, "ravi") is True

def test_odd_requests_are_refused():
    """Zero hours, or a room that does not exist, returns False"""
    b = RoomBook(["Kaveri"])
    assert b.book("Kaveri", 10, 0, "asha") is False, "0 hours is not a booking"
    assert b.book("Yamuna", 10, 1, "asha") is False, "there is no room called Yamuna"

def test_fifty_people_one_hour():
    """Fifty people try for the same hour, and exactly one gets it"""
    b = RoomBook(["Kaveri"])
    wins = [b.book("Kaveri", 9, 1, f"p{n}") for n in range(50)]
    assert wins.count(True) == 1, f"{wins.count(True)} people got the same hour"
```
--- checks
has-method RoomBook book
max-method-lines RoomBook 14
--- hint
Each room is like a show, and each hour is like a seat. Check every hour in the range first, then take them all, under the room's lock.
--- answer
```python
class RoomBook:
    def __init__(self, rooms: list[str]) -> None:
        self.slots: dict[str, dict[int, str]] = {r: {} for r in rooms}    # room -> hour -> person
        self.locks = {r: threading.Lock() for r in rooms}

    def book(self, room: str, start: int, hours: int, person: str) -> bool:
        wanted = range(start, start + hours)
        if room not in self.locks or not wanted:
            return False
        with self.locks[room]:
            if any(h in self.slots[room] for h in wanted):              # check all...
                return False
            for h in wanted:                                            # ...then take all
                self.slots[room][h] = person
            return True

rooms = RoomBook(["Kaveri", "Ganga"])
assert rooms.book("Kaveri", 10, 2, "asha")              # 10:00 to 12:00
assert not rooms.book("Kaveri", 11, 2, "ravi")          # overlaps 11:00
assert rooms.slots["Kaveri"].get(12) is None            # Ravi's failed try left nothing behind
assert rooms.book("Ganga", 11, 2, "ravi")               # a different room: no conflict
```
:::

## Interview notes

**Requirements:** per-show seat maps; hold 1 to 10 seats all or nothing; hold expires after 10 minutes; confirm after payment; overlapping racers: each seat to exactly one, never a half-hold; pricing as a Strategy. Out of scope: payment internals, cancellations, offers, waitlists.

**Classes:** `Show` (seats, lock), `SeatSlot` (state, hold id, expiry), `SeatState` enum, `Hold`, `BookingService` (`hold`, `confirm`, clock, pricing).

### Concurrency choices and why

- **The invariant:** a seat in a show is held or booked by at most one hold at a time. Holding several seats must check them all and take them all as one step.
- **One lock per show:** simple and correct for all-or-nothing, and different shows never wait for each other. A show has a few hundred seats and a few users at once, so contention per show is low. This is the first answer.
- **Per-seat locks** would allow more parallelism inside one show, but a multi-seat hold must then lock seats in a fixed order (sorted ids) to avoid deadlock, and roll back on failure. Say it, and say why you did not need it.
- **Lazy expiry:** no timer thread. Any seat whose hold has expired counts as available when someone looks at it. A background sweep can still clean up for reporting.
- **The database version** of the same rule: `UPDATE show_seats SET state = 'HELD', hold_id = ? WHERE show_id = ? AND seat_id IN (...) AND (state = 'AVAILABLE' OR (state = 'HELD' AND hold_expires_at < now()))`, inside a transaction, and check that the updated row count equals the number of seats; otherwise roll back. The conditional update is the lock.

### The Java version

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.ReentrantLock;

class MovieBookingDemo {
    enum SeatState { AVAILABLE, HELD, BOOKED }
    interface Clock { long millis(); }
    interface PricingStrategy { long price(Show show, List<String> seats); }

    static final class FakeClock implements Clock {
        final AtomicLong now = new AtomicLong(1_000_000);
        public long millis() { return now.get(); }
    }

    static final class SeatSlot {
        SeatState state = SeatState.AVAILABLE;
        String holdId;
        long holdExpiresAt;
    }

    static final class Show {
        final String id;
        final Map<String, SeatSlot> seats = new LinkedHashMap<>();
        final ReentrantLock lock = new ReentrantLock();     // one lock per show
        Show(String id, List<String> seatIds) {
            this.id = id;
            for (String s : seatIds) seats.put(s, new SeatSlot());
        }
    }

    record Hold(String id, String showId, String user, List<String> seats, long expiresAt) {}
    record Booking(String id, String showId, String user, List<String> seats, long amountPaise) {}

    static final class SeatUnavailable extends Exception {
        SeatUnavailable(String msg) { super(msg); }
    }

    static final class BookingService {
        private final ConcurrentHashMap<String, Show> shows = new ConcurrentHashMap<>();
        private final ConcurrentHashMap<String, Hold> holds = new ConcurrentHashMap<>();
        private final Clock clock;
        private final PricingStrategy pricing;
        private final long holdMillis;
        private final AtomicLong ids = new AtomicLong();

        BookingService(Clock clock, PricingStrategy pricing, long holdMillis) {
            this.clock = clock; this.pricing = pricing; this.holdMillis = holdMillis;
        }

        void addShow(Show show) { shows.put(show.id, show); }

        private boolean free(SeatSlot s, long now) {
            return s.state == SeatState.AVAILABLE || (s.state == SeatState.HELD && s.holdExpiresAt <= now);
        }

        Hold hold(String showId, String user, List<String> seatIds) throws SeatUnavailable {
            if (seatIds.isEmpty() || seatIds.size() > 10) throw new IllegalArgumentException("1 to 10 seats");
            Show show = shows.get(showId);
            show.lock.lock();
            try {
                long now = clock.millis();
                for (String id : seatIds) {                     // check every seat first...
                    SeatSlot s = show.seats.get(id);
                    if (s == null) throw new IllegalArgumentException("no seat " + id);
                    if (!free(s, now)) throw new SeatUnavailable(id);
                }
                Hold h = new Hold("H" + ids.incrementAndGet(), showId, user, List.copyOf(seatIds), now + holdMillis);
                for (String id : seatIds) {                     // ...then take them all: nobody saw a half state
                    SeatSlot s = show.seats.get(id);
                    s.state = SeatState.HELD; s.holdId = h.id(); s.holdExpiresAt = h.expiresAt();
                }
                holds.put(h.id(), h);
                return h;
            } finally { show.lock.unlock(); }
        }

        Booking confirm(String holdId, boolean paymentOk) throws SeatUnavailable {
            Hold h = holds.remove(holdId);
            if (h == null) throw new SeatUnavailable("unknown or used hold");
            Show show = shows.get(h.showId());
            show.lock.lock();
            try {
                long now = clock.millis();
                for (String id : h.seats()) {                   // still ours and not expired?
                    SeatSlot s = show.seats.get(id);
                    if (s.state != SeatState.HELD || !h.id().equals(s.holdId) || s.holdExpiresAt <= now)
                        throw new SeatUnavailable("hold expired");
                }
                if (!paymentOk) {                               // give the seats back at once
                    for (String id : h.seats()) show.seats.get(id).state = SeatState.AVAILABLE;
                    throw new SeatUnavailable("payment failed");
                }
                for (String id : h.seats()) show.seats.get(id).state = SeatState.BOOKED;
                return new Booking("B" + ids.incrementAndGet(), h.showId(), h.user(), h.seats(),
                                   pricing.price(show, h.seats()));
            } finally { show.lock.unlock(); }
        }
    }

    public static void main(String[] args) throws Exception {
        List<String> seatIds = new ArrayList<>();
        for (char row = 'A'; row <= 'C'; row++) for (int n = 1; n <= 10; n++) seatIds.add("" + row + n);
        FakeClock clock = new FakeClock();
        PricingStrategy pricing = (show, seats) -> seats.stream()
            .mapToLong(s -> s.startsWith("A") ? 40_000 : 25_000).sum();     // row A is premium
        BookingService svc = new BookingService(clock, pricing, 10 * 60_000);
        svc.addShow(new Show("S1", seatIds));

        // 50 users race for overlapping pairs of seats in row C.
        ExecutorService pool = Executors.newFixedThreadPool(16);
        CountDownLatch start = new CountDownLatch(1);
        List<Future<Hold>> tries = new ArrayList<>();
        for (int u = 0; u < 50; u++) {
            final int user = u;
            tries.add(pool.submit(() -> {
                start.await();
                int a = 1 + user % 9;                                       // C1+C2, C2+C3, ... overlap
                try { return svc.hold("S1", "u" + user, List.of("C" + a, "C" + (a + 1))); }
                catch (SeatUnavailable e) { return null; }
            }));
        }
        start.countDown();
        Map<String, String> owner = new HashMap<>();
        for (Future<Hold> f : tries) {
            Hold h = f.get();
            if (h == null) continue;
            for (String s : h.seats()) assert owner.put(s, h.id()) == null : "seat " + s + " held twice";
        }
        assert !owner.isEmpty() && owner.size() % 2 == 0;                   // whole pairs only, never half
        pool.shutdown();

        // Hold, pay, book; a second confirm of the same hold fails.
        Hold h = svc.hold("S1", "asha", List.of("A1", "B1"));
        Booking b = svc.confirm(h.id(), true);
        assert b.amountPaise() == 65_000;
        try { svc.confirm(h.id(), true); assert false; } catch (SeatUnavailable expected) {}

        // An expired hold frees its seats for the next user, and cannot be confirmed.
        Hold slow = svc.hold("S1", "ben", List.of("A5"));
        clock.now.addAndGet(10 * 60_000);
        Hold fast = svc.hold("S1", "chen", List.of("A5"));
        try { svc.confirm(slow.id(), true); assert false; } catch (SeatUnavailable expected) {}
        assert svc.confirm(fast.id(), true).seats().equals(List.of("A5"));
        System.out.println("booking ok, seats held in race: " + owner.size());
    }
}
```

### Extensions to rehearse

- **Many app servers:** the in-memory lock covers one process. Move the rule into the database (the conditional `UPDATE` above, or `SELECT ... FOR UPDATE` on the seat rows in sorted order), or into Redis with `SET seat:{show}:{seat} {holdId} NX PX 600000` per seat, rolling back the ones you got if any fails.
- **Payment is slow or retried:** make `confirm` idempotent by hold id (the second call returns the same booking instead of failing), and let the gateway's callback carry the hold id.
- **Expiry while paying:** extend the hold once when the user reaches the payment page, or accept a payment that arrives a few seconds late if the seats are still free, and refund otherwise. State the rule.
- **Seat map reads:** thousands of people view a popular show's map; serve it from a cache that may be a second stale, and let `hold` be the only exact check.
- **Fairness on a hot release:** a virtual waiting room in front of the booking page, letting users in at the rate the system can take.
