The slips are on the spike now. You write the program that takes them: it sends the customer a message for every step of the order.

There are two kinds of spikes. On one, a slip is **thrown away** when it's done (a queue, such as SQS). The other is more like a book.

## Watch two people read one book

```replay
one-book
```

That's how **Kafka** works. The messages stay in a **log**, and every reader has a bookmark. The team for messages and the team for analytics read the same log, each at its own speed, and nobody takes anything away from the others.

## Now your worker

`log.next()` gives you the event at the bookmark, or `None` at the end. `log.done()` moves the bookmark on. An event looks like this: `{"id": "e1", "phone": "asha", "text": "cooking"}`.

The question that matters: what if the worker dies **in the middle**?

```task
work-first
```

```task
twice
```

```task
poison
```

## The same crash, step by step

```scene
event-redelivery
```
