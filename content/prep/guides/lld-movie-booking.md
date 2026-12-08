---
id: lld-movie-booking
title: "LLD problem: movie ticket booking with seat holds"
track: lld
kind: problem
minutes: 90
summary: "Shows, seats and a two-step booking: hold the seats for a few minutes, then confirm after payment. All-or-nothing holds under one lock per show, lazy expiry with an injectable clock, and a test where 50 threads fight over the same seats. Java first, Python beside it, and how the same rule looks in a database."
language: java
javaReason: "Two people booking the same seat is a locking question. Java's ReentrantLock per show, ConcurrentHashMap of shows and real parallel threads let you show the race and its fix precisely. The Python version follows and is a fine answer in a Python round."
sources:
  - { title: "Java SE 21 API, java.util.concurrent.locks.ReentrantLock", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/locks/ReentrantLock.html" }
  - { title: "PostgreSQL docs, SELECT ... FOR UPDATE (row-level locks)", url: "https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE" }
  - { title: "Redis docs, SET with NX and PX (a lock with expiry)", url: "https://redis.io/docs/latest/commands/set/" }
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy" }
lastVerified: 2026-12-08
---

## The problem

Design the booking core of a movie ticket app. Users pick a show, pick seats, and pay. While they pay, the seats are held for them so nobody else can take them; if they do not pay in time, the seats go back. Two users must never get the same seat. Try it for 75 minutes with the template, then compare.

## Step 1: requirements

- Cinemas have screens; a show is a movie on a screen at a time. Each show has its own seat map (the same physical seat is separate per show).
- A user holds 1 to 10 seats in one show. **All or nothing**: if any seat is taken, nothing is held.
- A hold lasts a fixed time (say 10 minutes). Confirming after payment turns it into a booking; after expiry the seats are free again.
- Two users racing for overlapping seats: exactly one wins each seat, and nobody ends up with half a hold.
- Pricing varies by seat type and show time (a Strategy). Payment itself is out of scope: assume a gateway that says yes or no.
- Out of scope, mentioned: cancellations and refunds, offers, waitlists.

## Steps 2 to 4: entities and relationships

- `Movie`, `Screen` and `Show` (id, movie, screen, start time). `Seat` (id like "C7", type: regular or premium).
- `SeatState`: AVAILABLE, HELD, BOOKED. Each show keeps a map from seat id to its state and who holds it.
- `Hold` (id, show, user, seats, expires at). `Booking` (id, show, user, seats, amount).
- `BookingService`: `hold`, `confirm`, `release`. It owns the locks and the clock.
- `PricingStrategy`: amount for a list of seats in a show.

```
Show 1--* SeatSlot (state, holdId)
BookingService --> Show*, Hold*, Booking*
BookingService --> Clock, PricingStrategy (Strategy)
Hold --> Show, User, Seat*
```

## Step 5: concurrency choices and why

- **The invariant:** a seat in a show is held or booked by at most one hold at a time. Holding several seats must check them all and take them all as one step.
- **One lock per show:** simple and correct for all-or-nothing, and different shows never wait for each other. A show has a few hundred seats and a few users at once, so contention per show is low. This is the first answer.
- **Per-seat locks** would allow more parallelism inside one show, but a multi-seat hold must then lock seats in a fixed order (sorted ids) to avoid deadlock, and roll back on failure. Say it, and say why you did not need it.
- **Lazy expiry:** no timer thread. Any seat whose hold has expired counts as available when someone looks at it. A background sweep can still clean up for reporting.
- **The database version** of the same rule: `UPDATE show_seats SET state = 'HELD', hold_id = ? WHERE show_id = ? AND seat_id IN (...) AND (state = 'AVAILABLE' OR (state = 'HELD' AND hold_expires_at < now()))`, inside a transaction, and check that the updated row count equals the number of seats; otherwise roll back. The conditional update is the lock.

## Step 6: reference code (Java)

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

## Step 6b: the Python version

The same design: a lock per show, check every seat, then take them all.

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

## Step 7: extensions to rehearse

- **Many app servers:** the in-memory lock covers one process. Move the rule into the database (the conditional `UPDATE` above, or `SELECT ... FOR UPDATE` on the seat rows in sorted order), or into Redis with `SET seat:{show}:{seat} {holdId} NX PX 600000` per seat, rolling back the ones you got if any fails.
- **Payment is slow or retried:** make `confirm` idempotent by hold id (the second call returns the same booking instead of failing), and let the gateway's callback carry the hold id.
- **Expiry while paying:** extend the hold once when the user reaches the payment page, or accept a payment that arrives a few seconds late if the seats are still free, and refund otherwise. State the rule.
- **Seat map reads:** thousands of people view a popular show's map; serve it from a cache that may be a second stale, and let `hold` be the only exact check.
- **Fairness on a hot release:** a virtual waiting room in front of the booking page, letting users in at the rate the system can take.

## Self-review against the template

- The invariant is written down: one holder per seat per show, and holds are all or nothing.
- One lock per show, with a reason; per-seat locks named as the alternative, with their deadlock rule.
- Expiry is lazy and tested with a fake clock; a confirm after expiry fails.
- The race test runs 50 threads on overlapping seats and checks no seat is held twice and no half hold exists.
- The database version of the same rule is ready for the "now there are ten servers" follow-up.
