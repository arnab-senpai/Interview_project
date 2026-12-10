---
id: lld-pubsub
title: "LLD problem: pub-sub message queue"
track: lld
kind: problem
format: lesson
minutes: 90
summary: "An in-process message broker, grown from week 3's Observer: why a listener on the publisher's thread slows it, why one shared queue makes subscribers steal each other's messages, and the fix, an append-only log with an offset per subscriber. At-least-once delivery, bounded retries with dead letters, rewind. Python in the lesson; Java in the Interview notes."
language: java
javaReason: "Producers and consumers run on different threads, so the design is about safe hand-off: ReentrantReadWriteLock on the log, Condition to wake waiting consumers, AtomicLong offsets and an ExecutorService for consumer threads are exactly the tools. The Python version uses threading.Condition and is a fine answer in a Python round."
sources:
  - { title: "Apache Kafka docs, design: the log, consumer offsets and delivery semantics", url: "https://kafka.apache.org/documentation/#design" }
  - { title: "Java SE 21 API, java.util.concurrent.locks.Condition", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/locks/Condition.html" }
  - { title: "Python docs, threading.Condition", url: "https://docs.python.org/3/library/threading.html#condition-objects" }
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Observer" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design an in-memory pub-sub system. Publishers send messages to named topics. Subscribers get every message published after they joined, in order, each at their own speed: a slow subscriber must not hold up a fast one. A subscriber can also rewind and replay."

You started this problem in week 3. CityPark's lot announced spot changes to its listeners (boards, the app, analytics) with Observer, and a question at the end asked: "What if a listener is slow?" The answer was "put events on a queue and let a worker deliver them". This lesson does that properly. Give it 75 minutes with the template first.

## Step 1: requirements, as a conversation

- **You:** What does a subscriber get: every message, or does each message go to just one of them?
- **Interviewer:** Every subscriber gets every message of its topic.
- **You:** In what order?
- **Interviewer:** The order they were published.
- **You:** If a subscriber's handler fails on a message, is the message lost?
- **Interviewer:** No, retry it. But one bad message mustn't block the topic forever.
- **You:** So retry a few times, then set it aside in a dead-letter list and move on?
- **Interviewer:** Yes, three tries.
- **You:** Does a new subscriber see old messages?
- **Interviewer:** No, it starts from now. But any subscriber can rewind to replay.
- **You:** Saved to disk? Partitions, consumer groups, retention?
- **Interviewer:** All out of scope. Tell me how you'd add them.

Agreed, written at the top of the file:

- Topics; publish (key, payload); subscribe with a handler; unsubscribe; shut down.
- Every subscription sees every message of its topic, in publish order, at its own speed.
- A failing message is retried up to 3 times, then dead-lettered; delivery is **at least once**.
- New subscribers start at the end; any subscriber can rewind.
- Out of scope: disk, partitions, consumer groups, retention.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| message | frozen dataclass `Message` (offset, key, payload) | never changes once published |
| topic | class `Topic`: an append-only list and a condition to wake readers | the shared state |
| subscriber | class `Subscription` (handler, its own offset, its own thread, dead letters) | each moves at its own speed |
| handler | a function `Message -> None` | the Observer from week 3 |
| broker | class `Broker` (`publish`, `subscribe`, `shutdown`) | the one door for callers |
| offset | an `int` per subscription | where that subscriber is in the topic |

## Version 1: week 3's Observer

Week 3's lot called each listener directly. That is pub-sub with no queue at all, and it has a cost you can show in one line: the listener runs **on the publisher's thread**.

```python
import queue
import threading
from typing import Callable

class ObserverLot:
    def __init__(self) -> None:
        self.listeners: list[Callable[[str], None]] = []

    def park(self, plate: str) -> None:
        for listener in self.listeners:
            listener(f"{plate} parked")              # the gate waits until every listener returns

ran_on: list[str] = []
lot = ObserverLot()
lot.listeners.append(lambda event: ran_on.append(threading.current_thread().name))
gate = threading.Thread(target=lot.park, args=("KA01",), name="north-gate")
gate.start(); gate.join()
assert ran_on == ["north-gate"]                      # analytics ran inside the gate's thread
```

If analytics takes two seconds, the barrier lifts two seconds late. If the SMS service hangs, the gate hangs. The publisher's speed is tied to its slowest listener.

## Change request 1: "analytics must never slow the gate"

The obvious next step is a queue between them: the gate puts events on it and returns at once, and subscriber threads take events off it. Try it with two subscribers sharing one queue:

```python
shared: queue.Queue = queue.Queue()
shared.put("KA01 parked")
shared.put("KA02 parked")
board_got = shared.get()                             # the display board takes one event
app_got = shared.get()                               # the app takes the next one
assert (board_got, app_got) == ("KA01 parked", "KA02 parked")   # each missed the other's event
```

A queue **hands each item to one taker**. That is right for sharing work between workers, and wrong here: the board and the app both need **every** event.

:::think
Each subscriber needs every message, at its own pace. What if nobody ever removed anything? What is the smallest thing each subscriber would need to keep to know what it has already read?
:::

## The idea: a log with a bookmark per subscriber

**Keep every message in an append-only list, called a log. Each subscriber keeps its own position in it, called an offset: "I have handled everything before this number." Reading never removes anything, so every subscriber sees every message, and a slow one only falls behind itself.**

A real-world picture: a series on a streaming service. The episodes are there for everyone, in order. Each viewer is on their own episode. A fast viewer binges to the end; a slow one is on episode 3; neither affects the other. Rewatching is just going back to an earlier episode.

This is exactly how Kafka works, and it makes three requirements easy:

- **Every subscriber gets every message:** nobody removes anything.
- **Each at its own speed:** each subscription has its own thread and its own offset.
- **Rewind:** set the offset to a smaller number.

Step through two subscribers at different speeds:

```scene
pubsub-offsets
```

## Change request 2: a bad message, and when to move the offset

The SMS handler crashes on a message with a malformed phone number. Two decisions:

**When does the offset move?** If it moves **before** the handler runs and the handler crashes, the message is skipped for ever: that is **at most once**. If it moves **after** the handler succeeds, a crash means the message is tried again: that is **at least once**. Duplicates are possible (the handler ran, then the process died before the offset moved), so handlers should be safe to run twice. Choose at least once, and say so.

**What about a message that always fails?** Retrying for ever would block that subscriber's whole topic behind one message. Retry a fixed number of times, then put it in a **dead-letter** list for a person to look at, and move on.

## Change request 3: four gates publish at once

Appending to the log is check-then-act: "the next offset is the current length", then "add the message". Two publishers could get the same offset. One lock (inside a `threading.Condition`) guards the append. The same condition lets an idle subscriber **sleep** until something is appended, instead of spinning in a loop asking "anything new?".

There is one more race: a rewind can arrive while a subscriber is handling a message. When the handler finishes, the subscriber should move its offset forward only if nobody rewound it meanwhile. The reference code checks "is my offset still the one I started with?" under the subscription's own lock.

## Step 6: reference code, with tests

`threading.Condition` plays two roles here: it guards the log, and it wakes waiting subscribers. The test at the end runs four publishers at once, a fast and a slow subscriber, a poison message and a rewind.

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


## Mistakes reviewers see

- **One shared queue for all subscribers.** Each message goes to one of them. Use a log with offsets, or one queue per subscriber.
- **Calling handlers on the publisher's thread.** Back to week 3's Observer: a slow handler slows the publisher.
- **Moving the offset before the handler** and calling it reliable. That is at-most-once; say which guarantee you chose.
- **Retrying a poison message forever.** One bad message stops the subscriber. Bound the retries and dead-letter it.
- **A consumer loop that spins** (`while True: if new message...`) and burns a CPU core. Sleep on a condition.
- **No way to stop.** Threads need a `running` flag and a `join` on shutdown.

:::qa
? When is a queue the right answer, then?
When each message should be handled by **one** worker out of many, to share the work: sending emails, resizing images. That is a work queue, and `queue.Queue` with several workers is perfect for it. Pub-sub is "everyone gets everything". Kafka does both: within a consumer group, each message goes to one member; across groups, every group gets everything.
? Doesn't the log grow forever?
In this design, yes. Real systems have **retention**: delete messages older than a week, or beyond a size. A subscriber that falls behind the oldest kept message has to skip ahead and report the loss.
? Can I get exactly once?
Not from delivery alone: a crash between "handled" and "offset saved" always risks a repeat. What you can get is an exactly-once **effect**: make the handler idempotent, for example by remembering which message ids it has applied, or by writing with an upsert keyed by message id. The exercise below builds that.
? Why does a new subscriber start at the end?
Because that was the requirement: "messages published after they joined". Starting at offset 0 instead would replay all history, which some systems offer as an option ("earliest" in Kafka).
? Why does each subscription have its own thread?
So speeds are independent. With one shared delivery thread, a slow handler would delay every other subscriber. With a thread pool instead of a thread each, you need care that one subscription's messages are still handled in order.
:::

:::exercise Make a handler safe to run twice
After a rewind, or a crash before the offset moved, a handler can see the same message again. Write `Idempotent`, a wrapper around any handler that calls it at most once per message offset. (It is week 4's Decorator.)

```python
class Idempotent:
    def __init__(self, inner: Callable[[Message], None]) -> None:
        ...   # your code
    def __call__(self, m: Message) -> None:
        ...
```
--- hint
Remember the offsets already handled in a set. Add the offset only after the inner handler succeeds, so a failure can still be retried.
--- answer
```python
class Idempotent:
    def __init__(self, inner: Callable[[Message], None]) -> None:
        self.inner, self.done = inner, set()

    def __call__(self, m: Message) -> None:
        if m.offset in self.done:
            return                                     # seen it: do nothing
        self.inner(m)
        self.done.add(m.offset)                        # only after success

charged: list[str] = []
charge_once = Idempotent(lambda m: charged.append(m.payload))
for m in (Message(0, "k", "A"), Message(1, "k", "B"), Message(0, "k", "A")):   # offset 0 again
    charge_once(m)
assert charged == ["A", "B"]
```

In a real system the set lives in the database next to the effect, so both are saved together.
:::

:::exercise A new domain: unread messages in a chat room
A chat app has rooms. Each member has their own "read up to here" marker. Write `ChatRoom` with `post(author, text)` and `unread(member)`, which returns the messages the member hasn't seen yet and moves their marker. A member who joins sees only messages posted after they joined. No threads needed.
--- hint
It is the log idea with no threads: a list of messages, and a dictionary from member to offset. `join` sets the member's offset to the current length.
--- answer
```python
class ChatRoom:
    def __init__(self) -> None:
        self.log: list[str] = []
        self.read_up_to: dict[str, int] = {}

    def join(self, member: str) -> None:
        self.read_up_to[member] = len(self.log)

    def post(self, author: str, text: str) -> None:
        self.log.append(f"{author}: {text}")

    def unread(self, member: str) -> list[str]:
        start = self.read_up_to[member]
        self.read_up_to[member] = len(self.log)
        return self.log[start:]

room = ChatRoom()
room.join("asha")
room.post("asha", "dinner at 8?")
room.join("ravi")                                      # joins after the first message
room.post("asha", "or 9")
assert room.unread("ravi") == ["asha: or 9"]
assert room.unread("asha") == ["asha: dinner at 8?", "asha: or 9"]
assert room.unread("asha") == []                       # nothing new since
```
:::

## Interview notes

**Requirements:** topics; publish; subscribe; every subscription gets every message in order at its own speed; at-least-once with 3 retries then dead-letter; new subscribers start at the end; rewind. Out of scope: disk, partitions, groups, retention.

**Design:** append-only log per topic guarded by a condition (also wakes idle readers); a subscription per subscriber with its own offset and thread; offset moves after the handler succeeds; rewind wins over an in-flight advance.

### Patterns and why

- **A log, not a queue:** a queue deletes a message when one consumer takes it, so two subscribers would steal from each other. An append-only log with an offset per subscriber gives every subscriber every message, makes rewind trivial, and is exactly Kafka's model.
- **Observer** for handlers: the broker does not know what subscribers do with messages.
- **One thread per subscription** isolates speeds: a slow handler only delays its own offset.
- **Read-write lock on the log** (many readers, one appender), plus a condition so idle consumers sleep instead of spinning.
- **Offset advances after the handler succeeds** (at-least-once). Advancing before the handler would be at-most-once: a crash loses the message. Say which one you chose and why.

### The Java version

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

### Extensions to rehearse

- **Durability:** append each message to a file per topic (a segment) and keep offsets in a small file per subscription; on restart, each subscription continues from its saved offset. That is exactly what Kafka does, with segments and an offsets topic.
- **Partitions and consumer groups:** split a topic into partitions by hash of the key (order is kept per key, not per topic); a group of consumers shares the partitions, each partition read by one member. Scale is the number of partitions.
- **Retention:** drop old segments after a time or size limit; a subscription whose offset falls behind the oldest kept message must jump forward (and report the loss).
- **Exactly-once effect:** delivery stays at-least-once; make handlers idempotent by message id (store processed ids, or make the write an upsert).
- **Backpressure:** a bounded log for an in-memory broker: publishers block or get an error when the slowest subscriber is too far behind.
