---
id: lld-thread-safe-rate-limiter
title: "LLD problem: thread-safe rate limiter"
track: lld
kind: problem
minutes: 75
summary: "A per-client token bucket that many threads call at once: lazy refill, a ConcurrentHashMap of buckets, and two ways to make each bucket safe (a lock, or a lock-free compare-and-swap). Java first, Python beside it, with a test that 100 threads get exactly the right number of passes."
language: java
javaReason: "Thread safety is the point of the question, and ConcurrentHashMap.computeIfAbsent, synchronized and AtomicReference.compareAndSet make each safety choice explicit in the code. Java threads run in parallel, so the concurrency test really races. The Python version (dict plus threading.Lock) follows, and is a fine answer when the round is in Python."
sources:
  - { title: "Java SE 21 API, ConcurrentHashMap.computeIfAbsent (atomic per key)", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ConcurrentHashMap.html" }
  - { title: "Java SE 21 API, java.util.concurrent.atomic.AtomicReference", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/atomic/AtomicReference.html" }
  - { title: "Stripe engineering blog, Scaling your API with rate limiters (2017)", url: "https://stripe.com/blog/rate-limiters" }
  - { title: "Python docs, threading.Lock", url: "https://docs.python.org/3/library/threading.html#lock-objects" }
lastVerified: 2026-12-08
---

## The problem

Design a rate limiter class that an API server calls on every request: `tryAcquire(clientId)` returns true if the request may go ahead and false if it should get a 429. Each client may make up to `capacity` requests in a burst and then `refillPerSecond` requests per second after that. Many request threads call it at the same time. Try it for 45 minutes with the template, then compare. Last week's rate limiter design (HLD) is the distributed version of this; here everything lives in one process.

## Step 1: requirements to confirm

- Limit per client id. Same limits for everyone at first; per-plan limits are a follow-up.
- Allow bursts up to the capacity, then a steady rate: that points to a **token bucket**.
- Called on every request, so `tryAcquire` must be O(1) and must not make unrelated clients wait for each other.
- Exactly right under concurrency: 100 threads racing on a full bucket of 10 get exactly 10 passes.
- Time must be injectable, so tests do not sleep.
- Out of scope unless asked: many servers sharing one limit (that is the Redis design), and cleaning up idle clients (a follow-up below).

## Step 2: pick the algorithm

| Algorithm | Memory per client | Bursts | Accuracy | Note |
|---|---|---|---|---|
| Fixed window counter | One count and a window start | Up to 2x at a window edge | Rough | Simplest; one atomic counter |
| Sliding window log | One timestamp per request | No | Exact | Memory grows with the limit |
| Sliding window counter | Two counts | Smoothed | Close | Weights the last window's count |
| Token bucket | Tokens and last refill time | Yes, up to capacity | Exact for its model | What we build; used by Stripe and most API gateways |
| Leaky bucket | A queue | No, output is smooth | Exact | Queues instead of rejecting |

## Steps 3 to 5: the design

- **Interface:** `RateLimiter` with `tryAcquire(String clientId)`. The server depends on the interface, so swapping the algorithm is a Strategy (week 3).
- **Clock:** an interface returning nanoseconds. Production uses `System.nanoTime` (monotonic, so a wall-clock change cannot refill or drain buckets); tests use a fake they can move.
- **Lazy refill:** no background thread adds tokens. Each call works out how many tokens accrued since the last call: `tokens = min(capacity, tokens + elapsed * rate)`. No timers, and idle clients cost nothing.
- **Shared state, named:** the map of clients to buckets, and each bucket's tokens and last-refill time. The two bucket fields change together, so they need one lock or one atomic swap.
- **Map safety:** `ConcurrentHashMap.computeIfAbsent` creates a client's bucket once even when two threads see the client first at the same time. A plain `if (get == null) put` would let both create one and one request would bypass the limit.
- **Bucket safety:** each bucket has its own lock, so client A never waits for client B. One lock around the whole limiter would be correct but would make every request in the server queue on it.

## Step 6a: Java, one lock per bucket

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

## Step 6b: Java, lock-free with compare-and-swap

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

## Step 6c: the Python version

Same design: a dict of buckets, one lock per bucket, and a separate lock only for creating buckets, so two threads cannot both create one for a new client. The GIL makes the race rarer, not impossible, so the locks stay.

```python
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol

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
            self.last = max(now, self.last)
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
        bucket = self._buckets.get(client_id)
        if bucket is None:
            with self._create_lock:                       # check again inside: only one creator wins
                bucket = self._buckets.setdefault(
                    client_id, TokenBucket(self._capacity, self._rate, self._capacity, now))
        return bucket.try_take(now)

class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
    def __call__(self) -> float:
        return self.now

clock = FakeClock()
limiter: RateLimiter = TokenBucketLimiter(10, 5, clock)
results: list[bool] = []
results_lock = threading.Lock()
go = threading.Event()

def call() -> None:
    go.wait()
    ok = limiter.try_acquire("alice")
    with results_lock:
        results.append(ok)

threads = [threading.Thread(target=call) for _ in range(100)]
for t in threads: t.start()
go.set()
for t in threads: t.join()
assert results.count(True) == 10

assert limiter.try_acquire("bob")
clock.now += 0.2
assert limiter.try_acquire("alice") and not limiter.try_acquire("alice")
clock.now += 60
assert sum(limiter.try_acquire("alice") for _ in range(20)) == 10
```

## Step 7: the follow-ups

- **Memory grows with clients.** Evict buckets idle longer than `capacity / rate` seconds: by then they are full again, so dropping one and recreating it later changes nothing. A periodic sweep, or Caffeine's `expireAfterAccess` in Java, does it.
- **Per-plan limits.** Pass a `LimitPolicy` lookup (client id to capacity and rate) into the limiter instead of two numbers.
- **Return when to retry.** Return a result object with `allowed` and `retryAfterSeconds = (1 - tokens) / rate`, which becomes the `Retry-After` header on the 429.
- **Several app servers.** A lock in one JVM limits one server. Move the bucket into Redis and do refill-and-take in one Lua script so it is atomic there (week 4's design). Or keep a local limiter per server set to the global limit divided by the server count, which is cheap but uneven.
- **Fairness.** Token bucket rejects; it never queues. If the caller wants requests delayed instead of dropped, that is a leaky bucket with a bounded queue (the producer-consumer pattern from the concurrency chapter).

## Check yourself

- Why does a plain `get` then `put` on the map let a client exceed the limit?
- Why `System.nanoTime` and not `System.currentTimeMillis`?
- When is the CAS version slower than the locked one?
- What do you change for three app servers behind a load balancer?
