Only 17% of the orders moved, and the new machine works. But 82 new orders are gone, and one customer waited 182 ms. Both happened **during** the move.

A theatre can move its racks at night. Thali has customers at every hour, so it has to move them while people hand in coats.

```scene
late-coat
```

## Carry a few at a time

Copying a whole part in one go keeps both machines busy, and everybody else waits. So copy a small batch, let the customers in, and copy the next batch. The wait gets shorter, although the work stays the same.

```bars
one-go-or-many
```

`read(part, start, count)` gives you `count` orders, beginning at position `start`. You go on from where you stopped:

```python
coats = ["blue", "red", "green", "grey", "black"]
start, trips = 0, []
while True:
    batch = coats[start:start + 2]
    if not batch:
        break
    trips.append(batch)
    start += len(batch)

trips    # gives [["blue", "red"], ["green", "grey"], ["black"]]
start    # gives 5
```

New orders are always added at the end of a part. So if some arrive while you copy, the loop finds them too.

```task
copy-in-batches
```

## Close the door for a moment

The loop ends when there's nothing left to copy. But one more order can come in right after you looked. You could look again, and then again. There's always a moment left between the last look and the change on the board.

So close the old rack for that short moment:

```scene
close-the-door
```

First you copy almost everything with the door open, which takes long and disturbs nobody. Then you close the door, and only a handful of coats is left to carry. **Do the long part open, and only the short part closed.**

`old.close(part)` closes the door. Reading still works, so customers can still see their orders.

```task
close-and-switch
```

## Say "not now"

A closed part refuses new orders with an error, `Closed`. That's what you want, but nobody should see a crash. Tell the caller honestly that the order isn't stored, and the app sends it again a moment later.

```python
def hand_in(coat):
    raise Closed("this rack is about to move")

try:
    hand_in("blue coat")
    answer = True
except Closed:
    answer = False
answer    # gives False
```

```task
say-not-now
```

## What about one very big customer?

Lotus Office Lunch places 4% of all orders. Its orders are all in one part, so the machine with that part has more to do. If it grows to 40%, moving parts won't help you: a part can move, but a single customer can't be split by this rule.

That's called a **hot key**. The usual cure is a special rule for the few biggest ones, for example a key like `lotus-1` to `lotus-8` that spreads their new orders over eight parts. The price is that reading has to ask eight places. So do it only for customers that need it, and measure first who they are.

## What real systems add

Here the board is a list in one program. In real life, many servers need it, and for a moment some of them have an old copy. So the machines check it as well: if you ask the wrong one, it tells you where the part lives now. And if the machine that moves the parts dies halfway, somebody has to finish the job. Who that is, is the question of module 7.
