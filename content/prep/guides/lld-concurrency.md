---
id: lld-concurrency
title: "LLD basics: concurrency (threads, locks, atomics, producer-consumer, read-write locks)"
track: lld
kind: chapter
minutes: 90
summary: "The five tools every 'make it thread-safe' follow-up needs: what a race is, locks, atomics, producer-consumer with a bounded queue, and read-write locks, plus how to avoid deadlock. Java first, Python beside each one."
language: java
javaReason: "java.util.concurrent has the exact tools these questions test (ReentrantLock, Condition, AtomicLong, ConcurrentHashMap, BlockingQueue, ReadWriteLock), and Java threads run in parallel on many cores, so a race shows up when you run it. Python's GIL hides many races in small demos, and it has no built-in read-write lock. Each Java block has a Python version beside it so you can answer in either."
sources:
  - { title: "Java SE 21 API, package java.util.concurrent", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/package-summary.html" }
  - { title: "Java SE 21 API, java.util.concurrent.locks.ReentrantReadWriteLock", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/locks/ReentrantReadWriteLock.html" }
  - { title: "Python docs, threading (Lock, Condition, Thread)", url: "https://docs.python.org/3/library/threading.html" }
  - { title: "Python docs, queue (Queue, task_done, join)", url: "https://docs.python.org/3/library/queue.html" }
  - { title: "Brian Goetz et al., Java Concurrency in Practice (Addison-Wesley, 2006)", url: "https://jcip.net/" }
lastVerified: 2026-12-08
---

## Why this comes up in LLD rounds

Almost every LLD problem ends with "now many threads call this at once". Parking lot: two cars get the same spot. Booking: two users buy the same seat. Rate limiter: two requests both see 1 token left and both pass. The interviewer wants three things: you can name the shared state, you pick the smallest tool that protects it, and you know what that tool costs. This chapter gives you the five tools in the order you reach for them.

## Java or Python here, and why

| | Java | Python (CPython 3.12) |
|---|---|---|
| Threads run in parallel | Yes, on every core | No for Python code: the GIL lets one thread run bytecode at a time. Free-threaded 3.13+ builds remove it, but are opt-in |
| Races visible in a small test | Yes, a plain `count++` loses updates quickly | Rarely, which is worse: the bug is there but hides |
| Built-in tools | Locks, Conditions, atomics, concurrent maps and queues, read-write locks, executors | Lock, RLock, Condition, Semaphore, Event, queue.Queue, executors. No atomics, no read-write lock |
| What the interviewer expects | `synchronized`, `ReentrantLock`, `AtomicLong`, `ConcurrentHashMap` by name | A `threading.Lock` around the critical section, `queue.Queue` for hand-off |
| Best for | Any question where thread safety is the point | Questions where concurrency is one follow-up among several |

The rule we use in this plan: if the question is about concurrency, answer in Java. Otherwise stay in Python and add a lock where it is needed. Even with the GIL, `count += 1` in Python is a read, an add and a write, and a thread switch can land between them, so Python code still needs locks.

## Tool 1: see the race, then fix it with a lock or an atomic

A race happens when two threads read and write the same data and the result depends on timing. `count++` is three steps: read count, add 1, write count. Two threads both read 41, both write 42, and one increment is lost.

Three fixes, smallest first. An **atomic** (`AtomicLong.incrementAndGet`) does the read-add-write as one CPU instruction (compare-and-swap). Use it when the shared state is one number. A **lock** (`synchronized` or `ReentrantLock`) makes a block of code run by one thread at a time. Use it when two or more fields must change together. **Confinement** (each thread has its own copy, combine at the end) needs no lock at all and is often the fastest.

```java
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.locks.ReentrantLock;

class RaceDemo {
    static long plain = 0;                         // shared, unprotected
    static final AtomicLong atomic = new AtomicLong();
    static long locked = 0;
    static final ReentrantLock lock = new ReentrantLock();

    public static void main(String[] args) throws Exception {
        int threads = 4, perThread = 100_000;
        ExecutorService pool = Executors.newFixedThreadPool(threads);
        CountDownLatch done = new CountDownLatch(threads);
        for (int t = 0; t < threads; t++) {
            pool.submit(() -> {
                for (int i = 0; i < perThread; i++) {
                    plain++;                       // read, add, write: not atomic
                    atomic.incrementAndGet();      // one compare-and-swap step
                    lock.lock();
                    try { locked++; } finally { lock.unlock(); }  // always unlock in finally
                }
                done.countDown();
            });
        }
        done.await();
        pool.shutdown();
        long expected = (long) threads * perThread;
        assert atomic.get() == expected;
        assert locked == expected;
        assert plain <= expected;                  // usually less: lost updates
        System.out.println("plain=" + plain + " atomic=" + atomic.get() + " locked=" + locked);
    }
}
```

`synchronized (this) { ... }` does the same as the lock here with less code. Reach for `ReentrantLock` when you need what `synchronized` cannot do: `tryLock` with a timeout, a fair queue, or more than one `Condition` (Tool 3).

The Python version. There is no atomic integer, so the lock is the tool.

```python
import threading

class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self) -> None:
        with self._lock:          # "with" releases even if the body raises, like finally
            self._value += 1      # still read, add, write: the GIL does not make this atomic

    @property
    def value(self) -> int:
        with self._lock:
            return self._value

c = Counter()
workers = [threading.Thread(target=lambda: [c.increment() for _ in range(10_000)]) for _ in range(4)]
for w in workers: w.start()
for w in workers: w.join()
assert c.value == 40_000
```

## Tool 2: thread pools, not raw threads

Creating a thread per task is slow and unbounded: a spike of 10,000 requests makes 10,000 threads. A pool keeps a fixed number of workers and a queue of tasks. In Java that is `ExecutorService` (`Executors.newFixedThreadPool(n)`, and since Java 21 `Executors.newVirtualThreadPerTaskExecutor()` for many blocking tasks). In Python it is `concurrent.futures.ThreadPoolExecutor`. Both return futures you can wait on. Say "I would submit these to a bounded pool" in the interview, and size it: CPU-bound work wants about one thread per core, blocking I/O work wants more.

```python
from concurrent.futures import ThreadPoolExecutor

def fetch_price(item: str) -> int:
    return len(item) * 10   # stands in for a network call

with ThreadPoolExecutor(max_workers=4) as pool:
    prices = dict(zip(["tea", "coffee"], pool.map(fetch_price, ["tea", "coffee"])))
assert prices == {"tea": 30, "coffee": 60}
```

## Tool 3: producer-consumer with a bounded queue

Producers make work, consumers do it, and a queue sits between them. The queue must be **bounded**: if consumers are slow, producers block instead of filling memory. This is backpressure, the same idea as a message queue in HLD week 7. Two ways to stop consumers: a **poison pill** (a special item meaning "no more work") per consumer, or a shutdown flag plus a timeout on take.

In Java, use `ArrayBlockingQueue`: `put` blocks when full, `take` blocks when empty. Interviewers often ask you to build that queue yourself, which is the real test: a lock plus two conditions, `notFull` and `notEmpty`. Always wait in a `while` loop, never an `if`: a thread can wake up without the condition being true (a spurious wakeup, or another consumer got there first).

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

class ProducerConsumer {
    // The hand-built version: what ArrayBlockingQueue does inside.
    static final class BoundedBuffer<T> {
        private final Deque<T> items = new ArrayDeque<>();
        private final int capacity;
        private final ReentrantLock lock = new ReentrantLock();
        private final Condition notFull = lock.newCondition();
        private final Condition notEmpty = lock.newCondition();

        BoundedBuffer(int capacity) { this.capacity = capacity; }

        void put(T item) throws InterruptedException {
            lock.lock();
            try {
                while (items.size() == capacity) notFull.await();   // while, not if
                items.addLast(item);
                notEmpty.signal();
            } finally { lock.unlock(); }
        }

        T take() throws InterruptedException {
            lock.lock();
            try {
                while (items.isEmpty()) notEmpty.await();
                T item = items.removeFirst();
                notFull.signal();
                return item;
            } finally { lock.unlock(); }
        }
    }

    static final int POISON = -1;

    public static void main(String[] args) throws Exception {
        BoundedBuffer<Integer> buffer = new BoundedBuffer<>(2);    // small, so producers block
        int consumers = 3;
        ConcurrentHashMap<Integer, Boolean> seen = new ConcurrentHashMap<>();
        List<Thread> threads = new ArrayList<>();
        for (int c = 0; c < consumers; c++) {
            Thread t = new Thread(() -> {
                try {
                    while (true) {
                        int job = buffer.take();
                        if (job == POISON) return;
                        seen.put(job, true);
                    }
                } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            });
            t.start();
            threads.add(t);
        }
        for (int job = 0; job < 100; job++) buffer.put(job);
        for (int c = 0; c < consumers; c++) buffer.put(POISON);    // one pill per consumer
        for (Thread t : threads) t.join();
        assert seen.size() == 100;

        // The library version: same behaviour, no hand-written conditions.
        BlockingQueue<Integer> q = new ArrayBlockingQueue<>(2);
        Thread consumer = new Thread(() -> {
            try { for (int job; (job = q.take()) != POISON; ) seen.remove(job); }
            catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        });
        consumer.start();
        for (int job = 0; job < 100; job++) q.put(job);
        q.put(POISON);
        consumer.join();
        assert seen.isEmpty();
        System.out.println("all jobs handled");
    }
}
```

Python's `queue.Queue(maxsize=n)` is the `ArrayBlockingQueue`. Its `task_done` and `join` let the producer wait until every item is processed. The hand-built version uses one `threading.Condition` per wait reason, exactly like Java.

```python
import queue
import threading
from collections import deque

class BoundedBuffer:
    def __init__(self, capacity: int) -> None:
        self._items: deque = deque()
        self._capacity = capacity
        lock = threading.Lock()
        self._not_full = threading.Condition(lock)    # two conditions, one lock
        self._not_empty = threading.Condition(lock)

    def put(self, item) -> None:
        with self._not_full:
            while len(self._items) == self._capacity:
                self._not_full.wait()
            self._items.append(item)
            self._not_empty.notify()

    def take(self):
        with self._not_empty:
            while not self._items:
                self._not_empty.wait()
            item = self._items.popleft()
            self._not_full.notify()
            return item

POISON = object()
buf, seen = BoundedBuffer(2), set()
seen_lock = threading.Lock()

def consume() -> None:
    while (job := buf.take()) is not POISON:
        with seen_lock:
            seen.add(job)

consumers = [threading.Thread(target=consume) for _ in range(3)]
for t in consumers: t.start()
for job in range(100): buf.put(job)
for _ in consumers: buf.put(POISON)
for t in consumers: t.join()
assert seen == set(range(100))

# The library version, with task_done/join instead of a pill count.
q: queue.Queue = queue.Queue(maxsize=2)
done: list = []
def worker() -> None:
    while True:
        job = q.get()
        done.append(job * 2)
        q.task_done()
threading.Thread(target=worker, daemon=True).start()
for job in range(10): q.put(job)
q.join()                      # returns when every put item has had task_done
assert sorted(done) == [j * 2 for j in range(10)]
```

## Tool 4: read-write locks

When reads far outnumber writes (a config store, a cached catalogue), a plain lock makes readers wait for each other for no reason. A read-write lock lets many readers in together, and a writer gets the lock alone. Java has `ReentrantReadWriteLock`. Costs to say out loud: it is slower than a plain lock when the critical section is tiny, writers can starve if readers never stop (the fair mode helps), and you cannot upgrade a read lock to a write lock (it deadlocks). If reads are tiny, `ConcurrentHashMap` or an immutable snapshot swapped in with a `volatile` field is often better.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

class ReadWriteDemo {
    static final class Catalogue {
        private final Map<String, Integer> prices = new HashMap<>();
        private final ReadWriteLock rw = new ReentrantReadWriteLock();

        Integer price(String item) {
            rw.readLock().lock();                      // many readers at once
            try { return prices.get(item); } finally { rw.readLock().unlock(); }
        }

        void setPrice(String item, int price) {
            rw.writeLock().lock();                     // alone: no readers, no writers
            try { prices.put(item, price); } finally { rw.writeLock().unlock(); }
        }
    }

    public static void main(String[] args) throws Exception {
        Catalogue c = new Catalogue();
        c.setPrice("tea", 30);
        ExecutorService pool = Executors.newFixedThreadPool(8);
        List<Future<Integer>> reads = new ArrayList<>();
        for (int i = 0; i < 1000; i++) reads.add(pool.submit(() -> c.price("tea")));
        pool.submit(() -> c.setPrice("tea", 35)).get();
        for (Future<Integer> f : reads) { int p = f.get(); assert p == 30 || p == 35; }
        assert c.price("tea") == 35;
        pool.shutdown();
        System.out.println("reads ok");
    }
}
```

Python has no read-write lock, so if asked, build one from a `Condition`. This version prefers writers: once a writer is waiting, new readers wait too, so writers cannot starve.

```python
import threading

class ReadWriteLock:
    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._readers = 0
        self._writer = False
        self._writers_waiting = 0

    def acquire_read(self) -> None:
        with self._cond:
            while self._writer or self._writers_waiting:
                self._cond.wait()
            self._readers += 1

    def release_read(self) -> None:
        with self._cond:
            self._readers -= 1
            if self._readers == 0:
                self._cond.notify_all()

    def acquire_write(self) -> None:
        with self._cond:
            self._writers_waiting += 1
            while self._writer or self._readers:
                self._cond.wait()
            self._writers_waiting -= 1
            self._writer = True

    def release_write(self) -> None:
        with self._cond:
            self._writer = False
            self._cond.notify_all()

rw, prices, seen = ReadWriteLock(), {"tea": 30}, []
def read() -> None:
    rw.acquire_read()
    try:
        seen.append(prices["tea"])   # list.append is safe to share; assert in the main thread
    finally:
        rw.release_read()
def write() -> None:
    rw.acquire_write()
    try:
        prices["tea"] = 35
    finally:
        rw.release_write()
ts = [threading.Thread(target=read) for _ in range(20)] + [threading.Thread(target=write)]
for t in ts: t.start()
for t in ts: t.join()
assert set(seen) <= {30, 35} and len(seen) == 20
assert prices["tea"] == 35 and rw._readers == 0 and not rw._writer
```

## Tool 5: avoid deadlock with a lock order

A deadlock needs four things at once: locks are exclusive, a thread holds one lock while waiting for another, nobody takes a lock away, and there is a cycle (A waits for B, B waits for A). Break any one and it cannot happen. The usual fix in an interview breaks the cycle: **always take locks in one global order**, for example by account id. The classic case is a bank transfer where thread 1 moves money from X to Y while thread 2 moves from Y to X. Other answers: `tryLock` with a timeout and retry, or one coarser lock if contention is low.

```java
import java.util.concurrent.*;
import java.util.concurrent.locks.ReentrantLock;

class TransferDemo {
    static final class Account {
        final int id; long balance; final ReentrantLock lock = new ReentrantLock();
        Account(int id, long balance) { this.id = id; this.balance = balance; }
    }

    static void transfer(Account from, Account to, long amount) {
        Account first = from.id < to.id ? from : to;      // lock order by id breaks the cycle
        Account second = first == from ? to : from;
        first.lock.lock();
        try {
            second.lock.lock();
            try {
                if (from.balance < amount) return;
                from.balance -= amount;
                to.balance += amount;
            } finally { second.lock.unlock(); }
        } finally { first.lock.unlock(); }
    }

    public static void main(String[] args) throws Exception {
        Account x = new Account(1, 1_000), y = new Account(2, 1_000);
        ExecutorService pool = Executors.newFixedThreadPool(4);
        for (int i = 0; i < 10_000; i++) {
            pool.submit(() -> transfer(x, y, 1));
            pool.submit(() -> transfer(y, x, 1));          // opposite direction, no deadlock
        }
        pool.shutdown();
        assert pool.awaitTermination(10, TimeUnit.SECONDS) : "deadlocked";
        assert x.balance + y.balance == 2_000;              // money is never created or lost
        System.out.println("x=" + x.balance + " y=" + y.balance);
    }
}
```

## What to say in the round

- Name the shared state first: "the spot map and the free count change together, so one lock covers both."
- Pick the smallest tool: confinement, then an atomic for one value, then a lock for several, then a read-write lock if reads dominate.
- Keep the critical section short: compute outside the lock, change state inside it. Never call out to the network or a callback while holding a lock.
- Check-then-act is the classic bug: `if (map.get(k) == null) map.put(k, v)` races even on a `ConcurrentHashMap`. Use `putIfAbsent` or `computeIfAbsent`, which do both steps atomically.
- One process is not the whole system: a lock in one JVM does nothing for two app servers. Then the shared state moves to Redis or the database (week 4's rate limiter design used a Lua script for the same reason).

## Check yourself

- Why does `count += 1` need a lock in Python even with the GIL?
- Why must `await` and `wait` sit inside a `while` loop?
- When is a read-write lock slower than a plain lock?
- Two threads transfer in opposite directions. Which of the four deadlock conditions does lock ordering break?
