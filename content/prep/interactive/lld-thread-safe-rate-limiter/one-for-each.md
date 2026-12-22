The bucket works. Now each client needs one of their own, and a hundred threads ask at the same time.

There are **two** places where threads can get in each other's way:

1. Two requests of the same client want the **last token** in a bucket.
2. A brand-new client sends two requests at once. Both see "no bucket yet", both make a full one, and the second one replaces the first. The client got in once too often.

## How big should the lock be?

A supermarket could let only one customer at a time through the door. That would be right, and terribly slow. Instead, each checkout has a line of its own. Two people at the same one wait for each other. Two people at different ones don't.

So: **one lock for each bucket**. And one more for the list of buckets, but only for the rare moment when a new client comes.

In the kit, `Bucket` already has its `lock`. `Clients` is the list: `get(name)` gives you the bucket or `None`, and `put(name, bucket)` adds one. Again, the tests arrange the worst moment: right after your `get`, another request comes.

```task
each-client
```

```task
first-two
```

```task
forget
```
