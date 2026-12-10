---
id: lld-thread-safe-rate-limiter
title: "LLD problem: thread-safe rate limiter"
track: lld
kind: problem
format: lesson
minutes: 75
summary: "A per-client token bucket that many threads call at once, built from a fixed-window counter that lets double through at the minute edge. Lazy refill, one lock per bucket, a lock only for creating buckets, and a test that 100 racing threads get exactly the burst. Python in the lesson; the Java versions (locked and lock-free) in the Interview notes."
language: java
javaReason: "Thread safety is the point of the question, and ConcurrentHashMap.computeIfAbsent, synchronized and AtomicReference.compareAndSet make each safety choice explicit in the code. Java threads run in parallel, so the concurrency test really races. The Python version (dict plus threading.Lock) follows, and is a fine answer when the round is in Python."
sources:
  - { title: "Java SE 21 API, ConcurrentHashMap.computeIfAbsent (atomic per key)", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ConcurrentHashMap.html" }
  - { title: "Java SE 21 API, java.util.concurrent.atomic.AtomicReference", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/atomic/AtomicReference.html" }
  - { title: "Stripe engineering blog, Scaling your API with rate limiters (2017)", url: "https://stripe.com/blog/rate-limiters" }
  - { title: "Python docs, threading.Lock", url: "https://docs.python.org/3/library/threading.html#lock-objects" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design a rate limiter. Our API server calls it on every request: `try_acquire(client_id)` says yes, or no (the server then answers 429 Too Many Requests). Many request threads call it at the same time."

CityPark has a mobile app now, and its "find me a free spot" API is public. Last week, one partner's buggy script called it 300 times a second and slowed the app down for everyone. The fix is a limit per client.

This is two problems in one: pick a limiting rule, then make it correct when 100 threads call it at once. The second half is why it sits in concurrency week. Give it 45 minutes with the template first, then read on.

## Step 1: requirements, as a conversation

- **You:** Is the limit per client, per user, or for the whole server?
- **Interviewer:** Per client id. Same limit for everyone, for now.
- **You:** Is a short burst fine? A phone that wakes up may send five calls at once.
- **Interviewer:** Yes. Say up to 10 at once, then 5 a second after that.
- **You:** When a request is over the limit, do we drop it or make it wait?
- **Interviewer:** Drop it, with a 429.
- **You:** How exact under concurrency? If 100 requests from one client arrive together on a full bucket of 10...
- **Interviewer:** Exactly 10 get through. Not 11.
- **You:** One server, or several sharing the limit?
- **Interviewer:** One process for now. I may ask about several later.
- **You:** Can I pass in the clock, so tests don't have to sleep?
- **Interviewer:** Please do.

Agreed, written at the top of the file:

- Limit per client id: bursts up to 10, then a steady 5 per second. Over the limit: reject.
- `try_acquire` is called on every request: O(1), and client A must never wait for client B.
- Exact under concurrency: 100 racing calls on a full bucket of 10 give exactly 10 passes.
- The clock is injected. One process; many servers is a follow-up.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| rate limiter | interface `RateLimiter` with `try_acquire` | the server depends on it; the rule behind it may change (Strategy, week 3) |
| a client's allowance | class `TokenBucket` (tokens, last refill time, a lock) | holds the state that must change together |
| all clients | a dict from client id to bucket | O(1) lookup |
| clock | a function returning seconds | tests move time by hand |
| request, response | not classes | the server owns them |

## Version 1: count requests per minute

The simplest rule: count each client's requests in the current minute, and reject above the limit. It is one dictionary and works for one thread:

```python
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol

class FixedWindowLimiter:
    def __init__(self, limit: int, window_sec: float, clock: Callable[[], float]) -> None:
        self.limit, self.window, self.clock = limit, window_sec, clock
        self.counts: dict[tuple[str, int], int] = {}    # (client, window number) -> requests

    def try_acquire(self, client_id: str) -> bool:
        key = (client_id, int(self.clock() // self.window))
        if self.counts.get(key, 0) >= self.limit:
            return False
        self.counts[key] = self.counts.get(key, 0) + 1
        return True

class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
    def __call__(self) -> float:
        return self.now

clock = FakeClock()
per_minute = FixedWindowLimiter(limit=10, window_sec=60, clock=clock)
assert sum(per_minute.try_acquire("partner") for _ in range(15)) == 10
```

## The change requests

**"The partner still overloads us at the top of every minute."** Look at what a fixed window allows:

```python
clock.now = 59.0                                        # last second of minute 0
edge = FixedWindowLimiter(limit=10, window_sec=60, clock=clock)
burst = sum(edge.try_acquire("partner") for _ in range(10))
clock.now = 60.0                                        # first second of minute 1: a fresh count
burst += sum(edge.try_acquire("partner") for _ in range(10))
assert burst == 20                                      # 20 requests in one second, twice the limit
```

The limit is right per window, but a burst that straddles the edge gets double. The rule should be about **rate**, not about the calendar.

**"And it runs on a server with 64 request threads."** `counts.get(...) >= limit` then `counts[key] = ... + 1` is check-then-act, the race from this week's concurrency lesson.

## The idea: a token bucket

**Token bucket: each client has a bucket that holds up to `capacity` tokens and refills at a steady `rate` per second. A request takes one token. No token, no entry.**

A real-world picture: a coffee machine that brews one cup every 12 seconds into a rack that holds 10. Ten people can grab a cup at once (the burst). After that, people get cups only as fast as the machine makes them (the rate). Nobody can take a cup that hasn't been made.

The trick that makes it cheap: **lazy refill**. No timer adds tokens. When a request arrives, the bucket works out how many tokens would have dripped in since the last request: `tokens = min(capacity, tokens + seconds_since_last * rate)`. An idle client costs nothing.

Here is one bucket, still without any locking:

```python
class UnsafeBucket:
    def __init__(self, capacity: float, rate: float, now: float) -> None:
        self.capacity, self.rate = capacity, rate
        self.tokens, self.last = capacity, now          # a new client starts full

    def try_take(self, now: float) -> bool:
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True

b = UnsafeBucket(capacity=10, rate=5, now=0.0)
assert sum(b.try_take(0.0) for _ in range(15)) == 10    # the burst
assert b.try_take(0.2) and not b.try_take(0.2)          # 0.2 s at 5 per second: one token
assert sum(b.try_take(100.0) for _ in range(15)) == 10  # a long idle refills only to capacity
```

No edge problem: at any moment, a client can have used at most `capacity` plus `rate` times the elapsed time.

## The race, and where the locks go

:::think
One token is left. Two threads of the same client call `try_take` at the same instant. Walk through the method line by line for both. How many pass? Now, a client's very first two requests arrive together: what happens in the dictionary of buckets?
:::

The first race, slowed down so it happens every time:

```python
last_token = UnsafeBucket(capacity=1, rate=0, now=0.0)
a_sees = last_token.tokens >= 1                         # thread A: "a token is left"
b_sees = last_token.tokens >= 1                         # thread B, before A takes it: "a token is left"
last_token.tokens -= 1                                  # A takes it
last_token.tokens -= 1                                  # B takes it too
assert a_sees and b_sees and last_token.tokens == -1    # two requests through on one token
```

There are two pieces of shared state, and each needs its own protection:

1. **Each bucket's `tokens` and `last`.** They change together, so one lock per bucket covers both. Per bucket, not one lock for the whole limiter: a global lock would be correct, but then every request on the server queues behind every other, and client A waits for client B.
2. **The dictionary of buckets.** If a new client's first two requests race, both can see "no bucket yet", both create one, and the second overwrites the first. One request then went through a bucket that no longer exists, so the client got an extra pass. Creating a bucket must be check-then-act under a lock. Lookups of existing buckets need no lock, and they are the common case.

A real-world picture for the per-bucket lock: each checkout lane at a supermarket has its own cashier. Two shoppers in the same lane go one after the other; shoppers in different lanes never wait for each other.

## Step 6: reference code

```python
class RateLimiter(Protocol):
    def try_acquire(self, client_id: str) -> bool: ...

@dataclass
class TokenBucket:
    capacity: float
    refill_per_sec: float
    tokens: float
    last: float
    lock: threading.Lock = field(default_factory=threading.Lock)

    def try_take(self, now: float) -> bool:
        with self.lock:                                   # tokens and last change together
            self.tokens = min(self.capacity, self.tokens + max(0.0, now - self.last) * self.refill_per_sec)
            self.last = max(now, self.last)               # never move time backwards
            if self.tokens < 1:
                return False
            self.tokens -= 1
            return True

class TokenBucketLimiter:
    def __init__(self, capacity: float, refill_per_sec: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._capacity, self._rate, self._clock = capacity, refill_per_sec, clock
        self._buckets: dict[str, TokenBucket] = {}
        self._create_lock = threading.Lock()

    def try_acquire(self, client_id: str) -> bool:
        now = self._clock()
        bucket = self._buckets.get(client_id)             # the common case: no lock
        if bucket is None:
            with self._create_lock:                       # rare: a new client
                bucket = self._buckets.setdefault(        # check again inside: only one creator wins
                    client_id, TokenBucket(self._capacity, self._rate, self._capacity, now))
        return bucket.try_take(now)
```

Two details worth saying out loud:

- `max(0.0, now - self.last)`: a thread that read the clock a moment earlier may get the lock a moment later. Without the `max`, its older time would make `now - last` negative and take tokens away.
- `time.monotonic`, not `time.time`: the wall clock can jump (an NTP correction, a daylight-saving change), and a jump backwards would drain every bucket. A monotonic clock only moves forward.

## Step 6b: tests that prove the rules

```python
clock = FakeClock()
limiter: RateLimiter = TokenBucketLimiter(10, 5, clock)
results: list[bool] = []
results_lock = threading.Lock()
go = threading.Event()

def call() -> None:
    go.wait()                                             # everyone starts together
    ok = limiter.try_acquire("alice")
    with results_lock:
        results.append(ok)

threads = [threading.Thread(target=call) for _ in range(100)]
for t in threads:
    t.start()
go.set()
for t in threads:
    t.join()
assert results.count(True) == 10                          # exactly the burst, not 11

assert limiter.try_acquire("bob")                         # other clients are unaffected
clock.now += 0.2
assert limiter.try_acquire("alice") and not limiter.try_acquire("alice")
clock.now += 60
assert sum(limiter.try_acquire("alice") for _ in range(20)) == 10

# A new client's first requests race to create its bucket: still exactly 10.
first_calls: list[bool] = []
go2 = threading.Event()
def first_call() -> None:
    go2.wait()
    ok = limiter.try_acquire("carol")
    with results_lock:
        first_calls.append(ok)
threads = [threading.Thread(target=first_call) for _ in range(50)]
for t in threads:
    t.start()
go2.set()
for t in threads:
    t.join()
assert first_calls.count(True) == 10
```

## Mistakes reviewers see

- **One lock around the whole limiter.** Correct, but every request on the server waits on it. Lock per bucket.
- **`if client not in buckets: buckets[client] = ...` with no lock.** Two first requests both create a bucket; one gets a free pass.
- **A background thread that adds tokens every second.** One timer per client, or one thread looping over a million buckets. Lazy refill needs neither.
- **`time.time()` for elapsed time.** The wall clock can jump. Use a monotonic clock, injected so tests control it.
- **Sleeping in tests.** Slow and flaky. Move a fake clock instead.
- **Holding the lock while logging or calling the metrics service.** Keep the critical section to the arithmetic.

:::qa
? Why floats for tokens? Wouldn't integers be safer?
Refill is fractional: 0.2 seconds at 5 per second is exactly one token, but 0.1 seconds is half. Floats keep the half for next time. If floats bother you, count in "milli-tokens" as integers: same idea, multiplied by 1,000.
? Is `dict.get` safe without a lock while another thread adds to the dict?
In CPython, a single `dict.get` or `setdefault` is safe to run alongside other dict operations: you get the old or the new state, never a broken one. What is not safe is your own check-then-act across two lines, which is why creation takes the lock. In Java, `ConcurrentHashMap.computeIfAbsent` does the check and the create as one step.
? Why does a new client start with a full bucket?
So a phone that wakes up and sends its five calls at once is not punished for being new. Starting empty is also valid, but say which you chose.
? How do I stop the dictionary growing forever?
A bucket that has been idle for `capacity / rate` seconds is full again, so deleting it and recreating it later changes nothing. Sweep idle buckets now and then, or use a cache with expiry after last access.
? Is this the same as week 4's HLD rate limiter?
Same rule, different scope. Here everything is in one process, so a lock works. With several servers each has its own lock, so the bucket moves into Redis and refill-and-take becomes one Lua script, which Redis runs as one step.
:::

:::exercise Tell the client when to retry
A 429 is friendlier with a `Retry-After` header. Write `retry_after(bucket, now)` that returns how many seconds until one token is available (0 if one already is), without taking a token or changing the bucket.

```python
def retry_after(bucket: TokenBucket, now: float) -> float:
    ...   # your code
```
--- hint
Compute the refilled token count the same way `try_take` does, but into a local variable. If it is below 1, the missing part divided by the rate is the wait.
--- answer
```python
def retry_after(bucket: TokenBucket, now: float) -> float:
    with bucket.lock:
        tokens = min(bucket.capacity, bucket.tokens + max(0.0, now - bucket.last) * bucket.refill_per_sec)
    return 0.0 if tokens >= 1 else (1 - tokens) / bucket.refill_per_sec

empty = TokenBucket(capacity=10, refill_per_sec=5, tokens=0.0, last=0.0)
assert abs(retry_after(empty, 0.0) - 0.2) < 1e-9       # one token takes 0.2 s at 5 per second
assert retry_after(empty, 0.2) == 0.0 and empty.tokens == 0.0   # nothing was taken or changed
```
:::

:::exercise A new domain: limits per plan
CityPark's partners are on plans now: "free" gets a burst of 5 and 1 per second, "pro" gets 50 and 20 per second. Write `PlanLimiter`, which takes a function from client id to plan name, and creates each client's bucket with that plan's numbers. Reuse `TokenBucket`.
--- hint
Same shape as `TokenBucketLimiter`. The only change is where capacity and rate come from when a bucket is created.
--- answer
```python
PLANS = {"free": (5, 1), "pro": (50, 20)}

class PlanLimiter:
    def __init__(self, plan_of: Callable[[str], str], clock: Callable[[], float]) -> None:
        self._plan_of, self._clock = plan_of, clock
        self._buckets: dict[str, TokenBucket] = {}
        self._create_lock = threading.Lock()

    def try_acquire(self, client_id: str) -> bool:
        now = self._clock()
        bucket = self._buckets.get(client_id)
        if bucket is None:
            capacity, rate = PLANS[self._plan_of(client_id)]
            with self._create_lock:
                bucket = self._buckets.setdefault(client_id, TokenBucket(capacity, rate, capacity, now))
        return bucket.try_take(now)

plan_clock = FakeClock()
plans = PlanLimiter(lambda cid: "pro" if cid.startswith("pro-") else "free", plan_clock)
assert sum(plans.try_acquire("free-1") for _ in range(100)) == 5
assert sum(plans.try_acquire("pro-1") for _ in range(100)) == 50
```

The limiter is closed for change and open for new plans: a "business" plan is one new line in `PLANS`.
:::

## Interview notes

**Requirements:** per-client limit, bursts up to capacity then a steady rate, reject over the limit, O(1), exact under concurrency (100 racing calls on 10 tokens gives exactly 10), injected clock, one process first.

**Algorithms to compare:**

| Algorithm | Memory per client | Bursts | Accuracy | Note |
|---|---|---|---|---|
| Fixed window counter | One count and a window start | Up to 2x at a window edge | Rough | Simplest; one atomic counter |
| Sliding window log | One timestamp per request | No | Exact | Memory grows with the limit |
| Sliding window counter | Two counts | Smoothed | Close | Weights the last window's count |
| Token bucket | Tokens and last refill time | Yes, up to capacity | Exact for its model | What we build; used by Stripe and most API gateways |
| Leaky bucket | A queue | No, output is smooth | Exact | Queues instead of rejecting |

**Design to say:** `RateLimiter` interface (Strategy for the algorithm); injected monotonic clock; lazy refill `tokens = min(capacity, tokens + elapsed * rate)`; buckets in a concurrent map created atomically (`computeIfAbsent` in Java, a creation lock plus `setdefault` in Python); one lock per bucket because tokens and last-refill change together; never one global lock.

### Java, one lock per bucket

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class LockedLimiterDemo {
    interface Clock { long nanos(); }
    interface RateLimiter { boolean tryAcquire(String clientId); }

    static final class FakeClock implements Clock {
        final AtomicLong now = new AtomicLong();
        public long nanos() { return now.get(); }
        void advanceMillis(long ms) { now.addAndGet(ms * 1_000_000L); }
    }

    static final class TokenBucket {
        private final double capacity, refillPerNano;
        private double tokens;
        private long last;

        TokenBucket(double capacity, double refillPerSecond, long now) {
            this.capacity = capacity;
            this.refillPerNano = refillPerSecond / 1e9;
            this.tokens = capacity;                       // a new client starts full
            this.last = now;
        }

        synchronized boolean tryTake(long now) {          // tokens and last change together
            tokens = Math.min(capacity, tokens + (now - last) * refillPerNano);
            last = now;
            if (tokens < 1) return false;
            tokens -= 1;
            return true;
        }
    }

    static final class TokenBucketLimiter implements RateLimiter {
        private final ConcurrentHashMap<String, TokenBucket> buckets = new ConcurrentHashMap<>();
        private final double capacity, refillPerSecond;
        private final Clock clock;

        TokenBucketLimiter(double capacity, double refillPerSecond, Clock clock) {
            this.capacity = capacity; this.refillPerSecond = refillPerSecond; this.clock = clock;
        }

        public boolean tryAcquire(String clientId) {
            long now = clock.nanos();
            TokenBucket b = buckets.computeIfAbsent(clientId,  // created once per client, atomically
                id -> new TokenBucket(capacity, refillPerSecond, now));
            return b.tryTake(now);
        }
    }

    public static void main(String[] args) throws Exception {
        FakeClock clock = new FakeClock();
        RateLimiter limiter = new TokenBucketLimiter(10, 5, clock);   // burst 10, then 5 per second

        // 100 threads race on one full bucket: exactly 10 pass.
        ExecutorService pool = Executors.newFixedThreadPool(16);
        CountDownLatch start = new CountDownLatch(1);
        List<Future<Boolean>> calls = new ArrayList<>();
        for (int i = 0; i < 100; i++)
            calls.add(pool.submit(() -> { start.await(); return limiter.tryAcquire("alice"); }));
        start.countDown();                                // release them all at once
        int passed = 0;
        for (Future<Boolean> f : calls) if (f.get()) passed++;
        assert passed == 10 : "passed " + passed;

        assert limiter.tryAcquire("bob");                 // other clients are unaffected
        assert !limiter.tryAcquire("alice");
        clock.advanceMillis(200);                         // 0.2 s at 5 per second = 1 token
        assert limiter.tryAcquire("alice");
        assert !limiter.tryAcquire("alice");
        clock.advanceMillis(60_000);                      // a long idle refills only to capacity
        int burst = 0;
        while (limiter.tryAcquire("alice")) burst++;
        assert burst == 10 : "burst " + burst;
        pool.shutdown();
        System.out.println("locked limiter ok");
    }
}
```

### Java, lock-free with compare-and-swap

The follow-up "can you do it without locks?" wants this. Keep the two fields in one immutable `State` object and swap the whole object with `AtomicReference.compareAndSet`. If another thread swapped first, the CAS fails and we retry with the fresh state. Nobody blocks, but under heavy contention on one key threads spin and redo work, so it is not automatically faster. Say that: the locked version is simpler to read and is the right first answer; CAS wins when contention per key is low and lock handoffs dominate.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class CasLimiterDemo {
    record State(double tokens, long last) {}

    static final class CasBucket {
        private final double capacity, refillPerNano;
        private final AtomicReference<State> state;

        CasBucket(double capacity, double refillPerSecond, long now) {
            this.capacity = capacity;
            this.refillPerNano = refillPerSecond / 1e9;
            this.state = new AtomicReference<>(new State(capacity, now));
        }

        boolean tryTake(long now) {
            while (true) {
                State cur = state.get();
                double refilled = Math.min(capacity, cur.tokens() + Math.max(0, now - cur.last()) * refillPerNano);
                if (refilled < 1) return false;           // no change to publish
                State next = new State(refilled - 1, Math.max(now, cur.last()));
                if (state.compareAndSet(cur, next)) return true;   // else someone beat us: retry
            }
        }
    }

    public static void main(String[] args) throws Exception {
        CasBucket bucket = new CasBucket(10, 5, 0);
        ExecutorService pool = Executors.newFixedThreadPool(16);
        CountDownLatch start = new CountDownLatch(1);
        List<Future<Boolean>> calls = new ArrayList<>();
        for (int i = 0; i < 100; i++)
            calls.add(pool.submit(() -> { start.await(); return bucket.tryTake(0); }));
        start.countDown();
        int passed = 0;
        for (Future<Boolean> f : calls) if (f.get()) passed++;
        assert passed == 10 : "passed " + passed;
        assert bucket.tryTake(200_000_000L);              // 0.2 s later: one token
        assert !bucket.tryTake(200_000_000L);
        pool.shutdown();
        System.out.println("cas limiter ok");
    }
}
```

Two details worth saying. `Math.max(0, now - last)` guards against a thread that read the clock earlier publishing after one that read it later; without it, a stale time would take tokens away. And `record State` is compared by reference in `compareAndSet`, which is what we want: it succeeds only if nobody swapped the object.

### Follow-ups

- **Memory grows with clients.** Evict buckets idle longer than `capacity / rate` seconds: by then they are full again, so dropping one and recreating it later changes nothing. A periodic sweep, or Caffeine's `expireAfterAccess` in Java, does it.
- **Per-plan limits.** Pass a `LimitPolicy` lookup (client id to capacity and rate) into the limiter instead of two numbers.
- **Return when to retry.** Return a result object with `allowed` and `retryAfterSeconds = (1 - tokens) / rate`, which becomes the `Retry-After` header on the 429.
- **Several app servers.** A lock in one JVM limits one server. Move the bucket into Redis and do refill-and-take in one Lua script so it is atomic there (week 4's design). Or keep a local limiter per server set to the global limit divided by the server count, which is cheap but uneven.
- **Fairness.** Token bucket rejects; it never queues. If the caller wants requests delayed instead of dropped, that is a leaky bucket with a bounded queue (the producer-consumer pattern from the concurrency chapter).

### Check yourself

- Why does a plain `get` then `put` on the map let a client exceed the limit?
- Why `System.nanoTime` and not `System.currentTimeMillis`?
- When is the CAS version slower than the locked one?
- What do you change for three app servers behind a load balancer?
