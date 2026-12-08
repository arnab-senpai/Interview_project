---
id: lld-pubsub
title: "LLD problem: pub-sub message queue"
track: lld
kind: problem
minutes: 90
summary: "An in-process message broker: topics, publishers, and subscribers that each read at their own pace from their own offset. An append-only log per topic, one consumer thread per subscription, at-least-once delivery with acknowledgements, and a bounded retry with a dead-letter list. Java first, Python beside it."
language: java
javaReason: "Producers and consumers run on different threads, so the design is about safe hand-off: ReentrantReadWriteLock on the log, Condition to wake waiting consumers, AtomicLong offsets and an ExecutorService for consumer threads are exactly the tools. The Python version uses threading.Condition and is a fine answer in a Python round."
sources:
  - { title: "Apache Kafka docs, design: the log, consumer offsets and delivery semantics", url: "https://kafka.apache.org/documentation/#design" }
  - { title: "Java SE 21 API, java.util.concurrent.locks.Condition", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/locks/Condition.html" }
  - { title: "Python docs, threading.Condition", url: "https://docs.python.org/3/library/threading.html#condition-objects" }
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Observer" }
lastVerified: 2026-12-08
---

## The problem

Design an in-memory pub-sub system. Publishers send messages to named topics. Subscribers subscribe to a topic and get every message published after they joined, in order, each at their own speed: a slow subscriber must not hold up a fast one. A subscriber can also rewind to an earlier position. Try it for 75 minutes with the template, then compare.

## Step 1: requirements

- Create topics; publish a message (key, payload) to a topic; subscribe with a handler; unsubscribe.
- Every subscription sees every message of its topic once, in publish order (at-least-once: a message whose handler throws is retried).
- Subscribers are independent: each has its own position (offset) and its own thread.
- Retry a failing message up to 3 times, then move it to a dead-letter list and go on, so one bad message does not block the topic forever.
- Rewind: reset a subscription's offset to replay messages.
- Out of scope, mentioned: persistence to disk, partitions and consumer groups, retention limits. All come back as extensions.

## Steps 2 to 4: entities and relationships

- `Message` (offset, key, payload, timestamp). Immutable.
- `Topic`: an append-only list of messages and a lock with a condition to wake readers when something is appended.
- `Subscription`: topic, handler, its own offset, its own consumer thread, its retry count, its dead letters.
- `Broker`: owns topics and subscriptions; `publish`, `subscribe`, `unsubscribe`, `shutdown`.

```
Broker 1--* Topic 1--* Message
Broker 1--* Subscription --> Topic, Handler (Observer)
```

## Step 5: patterns and why

- **A log, not a queue:** a queue deletes a message when one consumer takes it, so two subscribers would steal from each other. An append-only log with an offset per subscriber gives every subscriber every message, makes rewind trivial, and is exactly Kafka's model.
- **Observer** for handlers: the broker does not know what subscribers do with messages.
- **One thread per subscription** isolates speeds: a slow handler only delays its own offset.
- **Read-write lock on the log** (many readers, one appender), plus a condition so idle consumers sleep instead of spinning.
- **Offset advances after the handler succeeds** (at-least-once). Advancing before the handler would be at-most-once: a crash loses the message. Say which one you chose and why.

## Step 6: reference code (Java)

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;
import java.util.function.Consumer;

class PubSubDemo {
    record Message(long offset, String key, String payload) {}

    static final class Topic {
        final String name;
        private final List<Message> log = new ArrayList<>();
        private final ReentrantReadWriteLock rw = new ReentrantReadWriteLock();
        private final Lock signalLock = new ReentrantLock();
        private final Condition appended = signalLock.newCondition();

        Topic(String name) { this.name = name; }

        long append(String key, String payload) {
            long offset;
            rw.writeLock().lock();
            try {
                offset = log.size();
                log.add(new Message(offset, key, payload));
            } finally { rw.writeLock().unlock(); }
            signalLock.lock();
            try { appended.signalAll(); } finally { signalLock.unlock(); }   // wake sleeping consumers
            return offset;
        }

        Message read(long offset) {
            rw.readLock().lock();
            try { return offset < log.size() ? log.get((int) offset) : null; }
            finally { rw.readLock().unlock(); }
        }

        void awaitPast(long offset, long timeoutMs) throws InterruptedException {
            signalLock.lock();
            try { if (read(offset) == null) appended.await(timeoutMs, TimeUnit.MILLISECONDS); }
            finally { signalLock.unlock(); }
        }

        long size() {
            rw.readLock().lock();
            try { return log.size(); } finally { rw.readLock().unlock(); }
        }
    }

    static final class Subscription implements Runnable {
        final Topic topic;
        final Consumer<Message> handler;
        final AtomicLong offset;
        final int maxAttempts;
        final List<Message> deadLetters = Collections.synchronizedList(new ArrayList<>());
        volatile boolean running = true;

        Subscription(Topic topic, Consumer<Message> handler, long startOffset, int maxAttempts) {
            this.topic = topic; this.handler = handler;
            this.offset = new AtomicLong(startOffset); this.maxAttempts = maxAttempts;
        }

        public void run() {
            while (running) {
                Message m = topic.read(offset.get());
                if (m == null) {
                    try { topic.awaitPast(offset.get(), 50); } catch (InterruptedException e) { return; }
                    continue;
                }
                for (int attempt = 1; ; attempt++) {
                    try { handler.accept(m); break; }
                    catch (RuntimeException e) {
                        if (attempt >= maxAttempts) { deadLetters.add(m); break; }   // give up, keep going
                    }
                }
                offset.compareAndSet(m.offset(), m.offset() + 1);   // a rewind meanwhile wins
            }
        }

        void rewind(long to) { offset.set(to); }
    }

    static final class Broker {
        private final ConcurrentHashMap<String, Topic> topics = new ConcurrentHashMap<>();
        private final ExecutorService consumers = Executors.newCachedThreadPool();
        private final List<Subscription> subs = new CopyOnWriteArrayList<>();

        long publish(String topic, String key, String payload) {
            return topics.computeIfAbsent(topic, Topic::new).append(key, payload);
        }

        Subscription subscribe(String topic, Consumer<Message> handler) {
            Topic t = topics.computeIfAbsent(topic, Topic::new);
            Subscription s = new Subscription(t, handler, t.size(), 3);   // new subscribers start at the end
            subs.add(s);
            consumers.submit(s);
            return s;
        }

        void shutdown() throws InterruptedException {
            for (Subscription s : subs) s.running = false;
            consumers.shutdown();
            consumers.awaitTermination(5, TimeUnit.SECONDS);
        }
    }

    static void waitUntil(java.util.function.BooleanSupplier cond) throws InterruptedException {
        long deadline = System.currentTimeMillis() + 5_000;
        while (!cond.getAsBoolean()) {
            if (System.currentTimeMillis() > deadline) throw new AssertionError("timed out");
            Thread.sleep(5);
        }
    }

    public static void main(String[] args) throws Exception {
        Broker broker = new Broker();
        List<String> fast = Collections.synchronizedList(new ArrayList<>());
        List<String> slow = Collections.synchronizedList(new ArrayList<>());
        AtomicInteger poisonTries = new AtomicInteger();

        Subscription f = broker.subscribe("orders", m -> fast.add(m.payload()));
        Subscription s = broker.subscribe("orders", m -> {
            if (m.payload().equals("bad")) { poisonTries.incrementAndGet(); throw new IllegalStateException(); }
            try { Thread.sleep(2); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            slow.add(m.payload());
        });

        // Four publishers at once.
        ExecutorService pubs = Executors.newFixedThreadPool(4);
        for (int p = 0; p < 4; p++) {
            final int pub = p;
            pubs.submit(() -> { for (int i = 0; i < 25; i++) broker.publish("orders", "k" + pub, pub + ":" + i); });
        }
        pubs.shutdown();
        pubs.awaitTermination(5, TimeUnit.SECONDS);
        broker.publish("orders", "k", "bad");

        waitUntil(() -> fast.size() == 101 && slow.size() == 100 && s.deadLetters.size() == 1);
        assert fast.subList(0, 100).equals(slow);          // both saw the same order, each at its own speed
        for (int p = 0; p < 4; p++) {                       // and each publisher's messages stay in order
            final String prefix = p + ":";
            List<String> mine = fast.stream().filter(x -> x.startsWith(prefix)).toList();
            for (int i = 0; i < 25; i++) assert mine.get(i).equals(prefix + i);
        }
        assert poisonTries.get() == 3 && s.deadLetters.get(0).payload().equals("bad");

        f.rewind(98);                                       // replay the last three
        waitUntil(() -> fast.size() == 104);
        assert fast.subList(101, 104).equals(fast.subList(98, 101));
        broker.shutdown();
        System.out.println("pubsub ok");
    }
}
```

## Step 6b: the Python version

The same log-and-offset design. `threading.Condition` plays both roles: it guards the list and wakes waiting consumers.

```python
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

@dataclass(frozen=True)
class Message:
    offset: int
    key: str
    payload: str

class Topic:
    def __init__(self, name: str) -> None:
        self.name = name
        self._log: list[Message] = []
        self._cond = threading.Condition()

    def append(self, key: str, payload: str) -> int:
        with self._cond:
            m = Message(len(self._log), key, payload)
            self._log.append(m)
            self._cond.notify_all()
            return m.offset

    def read(self, offset: int, timeout: float) -> Message | None:
        with self._cond:
            if offset >= len(self._log):
                self._cond.wait(timeout)
            return self._log[offset] if offset < len(self._log) else None

    def __len__(self) -> int:
        with self._cond:
            return len(self._log)

@dataclass
class Subscription:
    topic: Topic
    handler: Callable[[Message], None]
    offset: int
    max_attempts: int = 3
    dead_letters: list[Message] = field(default_factory=list)
    running: bool = True
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def loop(self) -> None:
        while self.running:
            with self._lock:
                at = self.offset
            m = self.topic.read(at, timeout=0.05)
            if m is None:
                continue
            for attempt in range(1, self.max_attempts + 1):
                try:
                    self.handler(m)
                    break
                except Exception:
                    if attempt == self.max_attempts:
                        self.dead_letters.append(m)
            with self._lock:
                if self.offset == at:                 # a rewind meanwhile wins
                    self.offset = at + 1

    def rewind(self, to: int) -> None:
        with self._lock:
            self.offset = to

class Broker:
    def __init__(self) -> None:
        self._topics: dict[str, Topic] = {}
        self._lock = threading.Lock()
        self._threads: list[tuple[Subscription, threading.Thread]] = []

    def _topic(self, name: str) -> Topic:
        with self._lock:
            return self._topics.setdefault(name, Topic(name))

    def publish(self, topic: str, key: str, payload: str) -> int:
        return self._topic(topic).append(key, payload)

    def subscribe(self, topic: str, handler: Callable[[Message], None]) -> Subscription:
        t = self._topic(topic)
        sub = Subscription(t, handler, offset=len(t))
        th = threading.Thread(target=sub.loop, daemon=True)
        self._threads.append((sub, th))
        th.start()
        return sub

    def shutdown(self) -> None:
        for sub, th in self._threads:
            sub.running = False
            th.join()

def wait_until(cond: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 5
    while not cond():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.005)

broker = Broker()
fast: list[str] = []
slow: list[str] = []
tries = [0]

def slow_handler(m: Message) -> None:
    if m.payload == "bad":
        tries[0] += 1
        raise ValueError("poison")
    slow.append(m.payload)

f = broker.subscribe("orders", lambda m: fast.append(m.payload))
s = broker.subscribe("orders", slow_handler)
pubs = [threading.Thread(target=lambda p=p: [broker.publish("orders", f"k{p}", f"{p}:{i}") for i in range(25)])
        for p in range(4)]
for t in pubs: t.start()
for t in pubs: t.join()
broker.publish("orders", "k", "bad")

wait_until(lambda: len(fast) == 101 and len(slow) == 100 and len(s.dead_letters) == 1)
assert fast[:100] == slow and tries[0] == 3
for p in range(4):
    assert [x for x in fast if x.startswith(f"{p}:")] == [f"{p}:{i}" for i in range(25)]
f.rewind(98)
wait_until(lambda: len(fast) == 104)
assert fast[101:] == fast[98:101]
broker.shutdown()
```

## Step 7: extensions to rehearse

- **Durability:** append each message to a file per topic (a segment) and keep offsets in a small file per subscription; on restart, each subscription continues from its saved offset. That is exactly what Kafka does, with segments and an offsets topic.
- **Partitions and consumer groups:** split a topic into partitions by hash of the key (order is kept per key, not per topic); a group of consumers shares the partitions, each partition read by one member. Scale is the number of partitions.
- **Retention:** drop old segments after a time or size limit; a subscription whose offset falls behind the oldest kept message must jump forward (and report the loss).
- **Exactly-once effect:** delivery stays at-least-once; make handlers idempotent by message id (store processed ids, or make the write an upsert).
- **Backpressure:** a bounded log for an in-memory broker: publishers block or get an error when the slowest subscriber is too far behind.

## Self-review against the template

- Log plus per-subscriber offsets, with the reason a queue does not fit.
- Delivery guarantee stated (at-least-once) and where the offset moves to make it true.
- Slow subscriber isolation proven: both see the same order, each at its own pace.
- Poison message retried a bounded number of times, then dead-lettered.
- Rewind tested; concurrency points named (append lock, condition, offset update vs rewind).
