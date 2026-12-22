Nothing is lost when the leader dies. But what if it isn't dead?

A machine can freeze for ten seconds and then go on. The others can't tell the difference. All they see is that it doesn't answer. So they pick a new leader, and then the old one wakes up.

```scene
two-heads
```

This is called a **split brain**: two machines both believe that they are the leader. The old one isn't being bad. It simply hasn't heard the news, and it can't know that it hasn't.

## Give every leader a number

You can't stop Asha from believing that she's in charge. But the helpers can stop listening to her.

Each new head waiter gets a badge with the next number. The helpers remember the highest number they've seen, and take nothing from anybody with a lower one.

```scene
badges
```

In a database, this number is called a **term** or an **epoch**. `machine.term` is the highest one that a machine knows. `promise(term)` tells it a new one, and from then on it refuses everybody with a smaller number.

```python
helper = Machine("Bilal")
helper.promise(2)
try:
    helper.append(["a booking from Asha"], 1)    # badge 1 is too old
except Refused:
    answer = "no"
answer    # gives "no"
```

A new leader must get these promises **before** it reads the other lists. Otherwise the old leader could slip in an order after you looked.

```task
take-a-number
```

## Show it every time

A badge only helps if it's shown. So every `append` and `cut` on another machine takes the leader's number as its last argument.

`Refused` is a kind of `Failed`. So your loop in `save` already handles it: a machine that refuses isn't counted. The old leader gets no second machine, `save` says no, and nobody is promised anything.

```task
show-the-number
```

## Repair the old leader

The old leader may have written down orders that nobody else has. They were never confirmed, so they can go. But comparing **lengths** doesn't find them any more:

```scene
same-length
```

Go through both lists from the start, and stop at the first difference. Everything before that is fine. Everything after it is replaced.

```python
bilal = ["Rao", "Das", "Sen"]
asha = ["Rao", "Das", "Roy", "Nair"]
same = 0
while same < min(len(bilal), len(asha)) and bilal[same] == asha[same]:
    same += 1
same             # gives 2
bilal[same:]     # gives ["Sen"]
```

So Asha keeps 2 bookings, and then gets Sen.

```task
repair
```

## What real systems add

You have built the core of how many databases copy their data. The best-known full version is an algorithm called **Raft**. It also writes the leader's number next to **every order**, so that a machine can tell an old list from a new one even when leaders change twice in a row. And the machines vote for a leader by themselves. You'll build that part in module 7.
