---
id: lld-concurrency
title: "Concurrency: CityPark opens four gates"
track: lld
kind: chapter
format: lesson
minutes: 90
summary: "The five tools every 'make it thread-safe' follow-up needs, each met when CityPark runs four gates at once: a lock (and atomics, and not sharing at all) for a counter that loses cars, a thread pool, a bounded queue for a slow printer, copy-on-write and read-write locks for a price list, and lock ordering for wallet transfers that deadlock. Python in the lesson; Java in the Interview notes."
language: java
javaReason: "java.util.concurrent has the exact tools these questions test (ReentrantLock, Condition, AtomicLong, ConcurrentHashMap, BlockingQueue, ReadWriteLock), and Java threads run in parallel on many cores, so a race shows up when you run it. Python's GIL hides many races in small demos, and it has no built-in read-write lock. Each Java block has a Python version beside it so you can answer in either."
sources:
  - { title: "Java SE 21 API, package java.util.concurrent", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/package-summary.html" }
  - { title: "Java SE 21 API, java.util.concurrent.locks.ReentrantReadWriteLock", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/locks/ReentrantReadWriteLock.html" }
  - { title: "Python docs, threading (Lock, Condition, Thread)", url: "https://docs.python.org/3/library/threading.html" }
  - { title: "Python docs, queue (Queue, task_done, join)", url: "https://docs.python.org/3/library/queue.html" }
  - { title: "Eric Freeman and Elisabeth Robson, Head First Design Patterns (2nd ed., O'Reilly, 2020), for the teaching approach" }
  - { title: "Brian Goetz et al., Java Concurrency in Practice (Addison-Wesley, 2006)", url: "https://jcip.net/" }
lastVerified: 2026-12-10
---

## Before you start

Week 3's parking lot ended with one lock around "find a free spot and take it", so two gates could never hand out the same spot. That was one tool for one race. This lesson gives you the whole toolbox: five tools, each met when CityPark needs it.

The Learn part uses Python, so you can run every example and see each idea work. The Interview notes repeat each tool in Java, which is the language this plan uses when a round is **about** concurrency. The notes start with a table explaining why.

Three words first, because everything below uses them:

- **Thread**: one line of work running inside your program. Four gates means four threads running the same code at the same time.
- **Shared state**: data more than one thread can read and change, such as a counter or a dictionary of spots.
- **Race**: a bug where the result depends on which thread happens to run first. It shows up rarely, so it passes your tests and fails in production.

## The situation: CityPark opens four gates

CityPark is busy now. Four gates run at once, each in its own thread, and they share some things:

- a counter of cars today, shown on the owner's dashboard;
- one receipt printer in the office;
- the price list, which every gate reads and the owner changes at night;
- prepaid wallets that families move money between.

Each of these breaks in its own way when four threads touch it. We take them one at a time.

## Tool 1: the counter that loses cars

Every gate runs `cars_today += 1` when a car enters. That line looks like one step, but the computer does three: **read** the number, **add** one, **write** it back. Here are two gates doing those steps in an unlucky order, slowed down so it happens every time:

```python
import queue
import threading
from concurrent.futures import ThreadPoolExecutor

cars_today = 41
north_read = cars_today          # north gate reads 41
south_read = cars_today          # south gate reads 41, before north has written
cars_today = north_read + 1      # north writes 42
cars_today = south_read + 1      # south writes 42 as well
assert cars_today == 42          # two cars came in, but the count went up by one
```

:::think
Two cars entered and one was lost. Which two of the steps must never have another gate's step between them? What is the smallest change that makes sure of it?
:::

The read and the write must happen as **one step that nobody can split**. Code that must not be split like this is called a **critical section**. A **lock** protects it: only one thread can hold the lock at a time, and any other thread that asks for it waits until it is released.

A real-world picture: the key to a single-person washroom. Whoever holds the key is inside; everyone else waits in line, and the key is handed on when they come out.

```python
class CarCounter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def car_entered(self) -> None:
        with self._lock:                 # take the key; `with` hands it back even if the body raises
            self._value += 1             # read, add, write: nobody can step in between now

    @property
    def value(self) -> int:
        with self._lock:
            return self._value

counter = CarCounter()
gates = [threading.Thread(target=lambda: [counter.car_entered() for _ in range(10_000)]) for _ in range(4)]
for g in gates:
    g.start()
for g in gates:
    g.join()                             # wait for every gate to finish
assert counter.value == 40_000
```

Two other answers are worth knowing, because they are often better than a lock:

- **An atomic.** When the shared state is a single number, Java's `AtomicLong.incrementAndGet()` does read-add-write as one indivisible step with no lock. Python has no atomic integer, so in Python the lock is the answer.
- **Confinement: don't share at all.** Each gate keeps its own count, and the dashboard adds the four numbers when it wants a total. No lock is needed, because no data is shared. The exercise at the end builds this.

The order to reach for them: confinement if you can, an atomic for one value, a lock when two or more values must change together.

## Tool 2: don't start a thread per car

The obvious way to check plates in the background is `threading.Thread(target=check_plate).start()` for every car. On a festival day, 5,000 cars an hour means 5,000 threads, each with its own memory, all fighting for the CPU.

A **thread pool** keeps a fixed number of workers and a queue of jobs. You submit a job; a free worker picks it up; you get back a **future**, a ticket you can later exchange for the result.

```python
def check_plate(plate: str) -> str:
    return "ok" if not plate.startswith("BLK") else "blocked"   # stands in for a slow lookup

with ThreadPoolExecutor(max_workers=4) as pool:              # four workers, however many cars
    results = list(pool.map(check_plate, ["KA01-1", "BLK-7", "KA02-3"]))
assert results == ["ok", "blocked", "ok"]
```

How many workers? Work that keeps the CPU busy wants about one per core. Work that mostly waits on a network or a disk can use more.

## Tool 3: the receipt printer

Every gate prints a receipt on the one office printer, which is slow. The obvious fix calls the printer from the gate. Then the gate waits for the paper, and the barrier waits for the gate, and the queue of cars backs up onto the road.

The next idea is to have each gate append receipts to a shared list, which a printer thread empties. Gates no longer wait, but the list is shared (a race), and if the printer jams, the list grows until memory runs out.

:::think
You want gates never to wait on the printer, but you also don't want an endless pile of receipts if it jams. What should happen when the pile reaches, say, three?
:::

This is **producer-consumer**: producers (the gates) make work, a consumer (the printer) does it, and a **bounded queue** sits between them. "Bounded" is the important word. When the queue is full, a producer either waits, or gives up and does something else. That pushback is called **backpressure**.

A real-world picture: the order rail in a restaurant kitchen. Waiters clip orders on, cooks take them off. The rail has ten clips; when it is full, the waiter can't add an eleventh and has to tell the table to wait.

Python's `queue.Queue(maxsize=n)` is that rail, already thread-safe. `put` waits when the queue is full; `put_nowait` refuses instead, and the gate can fall back to sending the receipt by SMS:

```python
printer_queue: queue.Queue = queue.Queue(maxsize=3)
printed: list[str] = []
paper_jam = threading.Event()                   # the test controls when the printer works
picked_up = threading.Event()

def printer() -> None:
    while True:
        receipt = printer_queue.get()           # waits while the queue is empty
        if receipt is None:                     # a "poison pill": no more work, stop
            return
        picked_up.set()
        paper_jam.wait()                        # stuck until the jam is cleared
        printed.append(receipt)

def gate_receipt(plate: str, sms: list[str]) -> None:
    try:
        printer_queue.put_nowait(f"receipt {plate}")   # never block the gate
    except queue.Full:
        sms.append(plate)                       # backpressure: fall back to SMS

worker = threading.Thread(target=printer)
worker.start()
sms: list[str] = []
gate_receipt("KA-0", sms)
picked_up.wait()                                # the jammed printer is holding KA-0
for n in range(1, 6):
    gate_receipt(f"KA-{n}", sms)                # three fit in the queue, two go by SMS
paper_jam.set()                                 # jam cleared
printer_queue.put(None)                         # tell the printer to stop after the backlog
worker.join()
assert len(printed) + len(sms) == 6 and len(printed) == 4   # nothing lost, nothing piled up
```

Two details that interviewers check. First, the consumer needs a way to stop: here a **poison pill** (`None`), one per consumer. Second, if you build the queue yourself instead of using `queue.Queue`, a waiting thread must re-check its condition in a `while` loop, never an `if`, because it can wake up and find another thread got there first. The Interview notes build the queue by hand in Java and Python.

## Tool 4: the price list everyone reads

Every gate reads the price list for every car, hundreds of times a minute. The owner changes it once a night. A plain lock would make gates wait for each other just to **read**, which is safe to do together.

A **read-write lock** fixes that: many readers may hold it at once, but a writer holds it alone. A real-world picture: a notice board. Any number of people can read it together, but whoever is pinning up a new notice asks everyone to step back for a moment.

Java has one built in (`ReentrantReadWriteLock`); Python does not. In Python the simplest correct answer is often different: **never change the list in place**. Build a new dictionary and swap it in with one assignment. Readers always see either the whole old list or the whole new one, never half of each:

```python
class PriceList:
    def __init__(self, prices: dict[str, int]) -> None:
        self._prices = dict(prices)              # never changed after this
        self._write_lock = threading.Lock()      # only writers take it

    def price(self, vehicle: str) -> int:
        return self._prices[vehicle]             # readers take no lock: the dict they see never changes

    def update(self, changes: dict[str, int]) -> None:
        with self._write_lock:                   # two owners updating at once must not lose a change
            fresh = {**self._prices, **changes}  # build the new version on the side
            self._prices = fresh                 # one assignment swaps it in for everyone

prices = PriceList({"bike": 20, "car": 50})
seen: list[int] = []
readers = [threading.Thread(target=lambda: seen.extend(prices.price("car") for _ in range(1000)))
           for _ in range(4)]
for r in readers:
    r.start()
prices.update({"car": 60})
for r in readers:
    r.join()
assert set(seen) <= {50, 60} and prices.price("car") == 60
```

This is called **copy-on-write**. It suits data that is read constantly and changed rarely. If writes were frequent, copying the whole dictionary each time would cost too much, and a read-write lock would be the better tool.

## Tool 5: two wallets, two locks, stuck forever

Families move money between prepaid wallets. Each wallet has its own lock, so transfers between different wallets don't wait for each other. A transfer locks the wallet it takes from, then the wallet it pays into.

At the same moment, Asha sends 100 from wallet X to Y, and Ravi sends 50 from Y to X. Asha's thread locks X; Ravi's locks Y. Now Asha waits for Y, which Ravi holds, and Ravi waits for X, which Asha holds. Neither can go on, and neither will ever let go. That is a **deadlock**.

Step through it, and then through the fix:

```scene
deadlock-wallets
```

Here it is in code. A real deadlock would hang the program forever, so each thread asks for its second lock with a timeout and reports whether it got it. A barrier makes both threads hold their first lock before either asks for the second:

```python
x_lock, y_lock = threading.Lock(), threading.Lock()
both_hold_one = threading.Barrier(2)
both_tried = threading.Barrier(2)
got_second: dict[str, bool] = {}

def transfer_unordered(name: str, first: threading.Lock, second: threading.Lock) -> None:
    with first:
        both_hold_one.wait()                         # each thread now holds one lock
        got_second[name] = second.acquire(timeout=0.2)
        both_tried.wait()                            # nobody lets go until both have tried
        if got_second[name]:
            second.release()

asha = threading.Thread(target=transfer_unordered, args=("asha", x_lock, y_lock))   # X then Y
ravi = threading.Thread(target=transfer_unordered, args=("ravi", y_lock, x_lock))   # Y then X
asha.start(); ravi.start(); asha.join(); ravi.join()
assert got_second == {"asha": False, "ravi": False}  # each waited for the other: a deadlock
```

Four things must all be true for a deadlock: a lock is held by one thread at a time, a thread holds one lock while waiting for another, nobody can take a lock away, and the waiting forms a **cycle** (Asha waits for Ravi, Ravi waits for Asha). Break any one and deadlock can't happen.

The usual fix breaks the cycle: **every thread takes locks in the same order**, for example by wallet id. Both transfers now start with X. Whoever gets X first finishes; the other waits, then runs. No cycle is possible.

```python
class Wallet:
    def __init__(self, wallet_id: int, balance: int) -> None:
        self.id, self.balance = wallet_id, balance
        self.lock = threading.Lock()

def transfer(source: Wallet, target: Wallet, amount: int) -> bool:
    first, second = sorted((source, target), key=lambda w: w.id)   # one global order: by id
    with first.lock:
        with second.lock:
            if source.balance < amount:
                return False
            source.balance -= amount
            target.balance += amount
            return True

x, y = Wallet(1, 1_000), Wallet(2, 1_000)
with ThreadPoolExecutor(max_workers=8) as pool:
    for _ in range(2_000):
        pool.submit(transfer, x, y, 3)
        pool.submit(transfer, y, x, 2)               # opposite direction: no deadlock now
assert x.balance + y.balance == 2_000                # money is never created or lost
```

Other fixes you can mention: `acquire(timeout=...)` and retry with a short random pause, or one lock for all wallets if transfers are rare.

## Putting it together: what to say in a round

When an interviewer says "now make it thread-safe", go through the same three steps:

1. **Name the shared state.** "The spot map and the free count change together."
2. **Pick the smallest tool.** No sharing, then an atomic for one value, then a lock for several values, a bounded queue to hand work over, copy-on-write or a read-write lock when reads dominate.
3. **Keep the critical section short.** Compute outside the lock and change state inside it. Never call the network, a callback or a printer while holding a lock.

:::qa
? Python has the GIL. Doesn't that make my code thread-safe?
No. The GIL lets only one thread run Python bytecode at a time, but it can switch threads between any two bytecodes, and `count += 1` is several. The GIL makes races **rarer**, which is worse: the bug is still there, and it shows up once a week in production. Newer free-threaded Python builds drop the GIL entirely.
? Why `with lock:` instead of `lock.acquire()` and `lock.release()`?
If the code between them raises an exception, `release()` never runs and every other thread waits forever. `with` always releases, like Java's `try { ... } finally { lock.unlock(); }`.
? Is `queue.Queue` safe to share without my own lock?
Yes. It is built for exactly this and has its own lock inside. The same goes for Java's `ArrayBlockingQueue` and `ConcurrentHashMap`. Using these is usually better than writing your own.
? What does "check-then-act" mean?
Code that checks something and then acts on it, as two steps: `if spot is free: take spot`, or `if key not in d: d[key] = value`. Another thread can act between your check and your action. It is the most common race in LLD rounds. Put both steps under one lock, or use a method that does both at once (Java's `putIfAbsent`, Python's `dict.setdefault` under a lock).
? A lock in my program protects the data. What about two servers?
A lock only works inside one process. With two app servers, each has its own lock and they don't see each other. The shared state then moves to the database (a transaction or a unique constraint) or to Redis. Week 4's rate limiter design used a Lua script in Redis for exactly this reason.
? Threads or async?
Async (Python's `asyncio`) runs many waiting tasks on one thread and switches only where you write `await`, so plain code between awaits can't be interrupted. It suits many network waits. LLD concurrency questions almost always mean threads, so answer with threads unless asked.
:::

## When not to use them

Don't add locks to code that only one thread ever touches: it costs speed and makes readers think it is shared. Don't use a read-write lock for a tiny critical section: it is slower than a plain lock until reads are long or very frequent. Don't hand-build a bounded queue in production when `queue.Queue` exists; build one only when the interviewer asks you to. And when several locks are needed, first ask whether one lock would do: one coarse lock is often fast enough and can't deadlock.

:::exercise Count without a lock
Rewrite the car counter with **confinement**: each gate keeps its own count, so `car_entered` takes no lock. The dashboard's `total()` adds them up. Four gate threads each count 10,000 cars.

```python
class ConfinedCounter:
    def __init__(self, gates: int) -> None:
        ...   # your code
    def car_entered(self, gate: int) -> None:
        ...
    def total(self) -> int:
        ...
```
--- hint
Give each gate its own slot in a list. Each gate thread only ever writes its own slot, so no two threads write the same data.
--- answer
```python
class ConfinedCounter:
    def __init__(self, gates: int) -> None:
        self._counts = [0] * gates           # one slot per gate: never shared for writing

    def car_entered(self, gate: int) -> None:
        self._counts[gate] += 1              # only this gate's thread touches this slot

    def total(self) -> int:
        return sum(self._counts)             # may be a moment behind while gates run; exact once they stop

cc = ConfinedCounter(4)
threads = [threading.Thread(target=lambda g=g: [cc.car_entered(g) for _ in range(10_000)]) for g in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert cc.total() == 40_000
```

Note `lambda g=g:`. Without it, every lambda would see the loop's last `g`, and all four threads would write slot 3, which is a race again.
:::

:::exercise A new domain: the ticket counter at a stadium
Five turnstiles sell from one pool of 100 tickets. `sell()` must never sell ticket 101, and two turnstiles must never sell the same ticket number. Write `TicketPool.sell()`, returning the ticket number or `None` when sold out, and prove it with 5 threads each trying 30 sales.
--- hint
This is check-then-act: "is there a ticket left?" and "take the next number" must be one step. One lock around both.
--- answer
```python
class TicketPool:
    def __init__(self, total: int) -> None:
        self._next, self._total = 1, total
        self._lock = threading.Lock()

    def sell(self) -> int | None:
        with self._lock:                     # check and take, as one step
            if self._next > self._total:
                return None
            ticket = self._next
            self._next += 1
            return ticket

pool_of_100 = TicketPool(100)
sold: list[int] = []
sold_lock = threading.Lock()
def turnstile() -> None:
    for _ in range(30):
        t = pool_of_100.sell()
        if t is not None:
            with sold_lock:
                sold.append(t)
ts = [threading.Thread(target=turnstile) for _ in range(5)]
for t in ts:
    t.start()
for t in ts:
    t.join()
assert sorted(sold) == list(range(1, 101))  # all 100 sold, each exactly once
```
:::

## Your design toolbox

Added in this lesson:

- Before choosing a tool, name the shared state and what must change together.
- Prefer no sharing (confinement), then an atomic, then a lock; keep every critical section short.
- Hand work between threads through a bounded queue, and decide what a producer does when it is full (backpressure).
- For data read constantly and changed rarely, swap in a new copy instead of locking readers.
- When you hold more than one lock, take them in one global order.

## Interview notes

### Why this comes up in LLD rounds

Almost every LLD problem ends with "now many threads call this at once". Parking lot: two cars get the same spot. Booking: two users buy the same seat. Rate limiter: two requests both see 1 token left and both pass. The interviewer wants three things: you can name the shared state, you pick the smallest tool that protects it, and you know what that tool costs. This chapter gives you the five tools in the order you reach for them.

### Java or Python here, and why

| | Java | Python (CPython 3.12) |
|---|---|---|
| Threads run in parallel | Yes, on every core | No for Python code: the GIL lets one thread run bytecode at a time. Free-threaded 3.13+ builds remove it, but are opt-in |
| Races visible in a small test | Yes, a plain `count++` loses updates quickly | Rarely, which is worse: the bug is there but hides |
| Built-in tools | Locks, Conditions, atomics, concurrent maps and queues, read-write locks, executors | Lock, RLock, Condition, Semaphore, Event, queue.Queue, executors. No atomics, no read-write lock |
| What the interviewer expects | `synchronized`, `ReentrantLock`, `AtomicLong`, `ConcurrentHashMap` by name | A `threading.Lock` around the critical section, `queue.Queue` for hand-off |
| Best for | Any question where thread safety is the point | Questions where concurrency is one follow-up among several |

The rule we use in this plan: if the question is about concurrency, answer in Java. Otherwise stay in Python and add a lock where it is needed. Even with the GIL, `count += 1` in Python is a read, an add and a write, and a thread switch can land between them, so Python code still needs locks.

### Tool 1: see the race, then fix it with a lock or an atomic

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

### Tool 2: thread pools, not raw threads

Creating a thread per task is slow and unbounded: a spike of 10,000 requests makes 10,000 threads. A pool keeps a fixed number of workers and a queue of tasks. In Java that is `ExecutorService` (`Executors.newFixedThreadPool(n)`, and since Java 21 `Executors.newVirtualThreadPerTaskExecutor()` for many blocking tasks). In Python it is `concurrent.futures.ThreadPoolExecutor`. Both return futures you can wait on. Say "I would submit these to a bounded pool" in the interview, and size it: CPU-bound work wants about one thread per core, blocking I/O work wants more.

```python
from concurrent.futures import ThreadPoolExecutor

def fetch_price(item: str) -> int:
    return len(item) * 10   # stands in for a network call

with ThreadPoolExecutor(max_workers=4) as pool:
    prices = dict(zip(["tea", "coffee"], pool.map(fetch_price, ["tea", "coffee"])))
assert prices == {"tea": 30, "coffee": 60}
```

### Tool 3: producer-consumer with a bounded queue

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

### Tool 4: read-write locks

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

### Tool 5: avoid deadlock with a lock order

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

### What to say in the round

- Name the shared state first: "the spot map and the free count change together, so one lock covers both."
- Pick the smallest tool: confinement, then an atomic for one value, then a lock for several, then a read-write lock if reads dominate.
- Keep the critical section short: compute outside the lock, change state inside it. Never call out to the network or a callback while holding a lock.
- Check-then-act is the classic bug: `if (map.get(k) == null) map.put(k, v)` races even on a `ConcurrentHashMap`. Use `putIfAbsent` or `computeIfAbsent`, which do both steps atomically.
- One process is not the whole system: a lock in one JVM does nothing for two app servers. Then the shared state moves to Redis or the database (week 4's rate limiter design used a Lua script for the same reason).

### Check yourself

- Why does `count += 1` need a lock in Python even with the GIL?
- Why must `await` and `wait` sit inside a `while` loop?
- When is a read-write lock slower than a plain lock?
- Two threads transfer in opposite directions. Which of the four deadlock conditions does lock ordering break?
