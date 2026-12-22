Every order is announced now. But 26 orders were lost **after** that, on the kitchen's side, and 18 were cooked twice.

## Where was I?

The kitchen reads a lane of the stream event by event. It keeps a bookmark: the **position** of the next event. After a crash, it goes on from there.

So there are again two things to do, move the bookmark and cook. And again, something can happen in between.

```scene
bookmark
```

Bookmark first loses orders, and cooking first doubles them. This time there's a better way, and you know it already: the bookmark and the kitchen's orders are in the **same database**. So put them into one transaction.

```python
class Upstairs(Kitchen):
    def do(self, event):
        self.orders[event.order] = event.state

uma = Upstairs()
slip = Event(1, "Das 10:00", "booked")
tx = uma.begin()
tx.set_position(0, 1)
tx.apply(slip)
before = uma.position(0), len(uma.orders)
tx.commit()
before                                # gives (0, 0)
uma.position(0), len(uma.orders)      # gives (1, 1)
```

```task
one-step
```

## The same slip twice

Now the kitchen does each event in the lane exactly once. But some events are in the lane **twice**, because the relay crashed before it could tick them off.

Uma has the cure for that. Every slip has a number, and she keeps a list of the numbers that she has done.

```scene
numbers-done
```

```python
done, prepared = set(), []

for number, guest in [(1, "Das"), (2, "Rao"), (1, "Das")]:
    if number not in done:
        prepared.append(guest)
        done.add(number)

prepared    # gives ["Das", "Rao"]
```

In the kitchen's database, `seen(number)` asks if a number is on the list, and `tx.remember(number)` writes it down. Do that **in the same transaction** as the cooking. Otherwise you'd have two steps once more.

And don't forget to move the bookmark for an event that you skip. Or you will read it for ever.

A receiver that isn't bothered by a second copy is called **idempotent**. That's a word worth knowing. People often ask for a stream that delivers everything "exactly once". What they get in practice is delivery **at least once**, and a receiver that notices copies.

```task
skip-what-is-done
```
