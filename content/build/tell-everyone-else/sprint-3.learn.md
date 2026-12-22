Nothing is lost, and nothing is doubled. Still, the kitchen cooks 86 orders that were **cancelled**. How is that possible, if it reads every event once?

```scene
overtaken
```

Each event was right. Only the **order** was wrong.

## One lane for each order

A stream has several lanes, so that several readers can work at the same time. In each lane, the events stay in line. Between two lanes, nobody knows who is quicker.

You don't have to keep everything in line. Nobody cares if Mr Das or Mrs Rao is first. But the slips about Mr Das must stay in line **among themselves**. So they all have to go into the same lane.

You know how to do that from module 5: make a number of the name, and divide it by the number of lanes. `number_of` is here too.

```python
slips = [Event(1, "Das", "booked"), Event(2, "Roy", "booked"), Event(3, "Das", "cancelled")]

[slip.number % 4 for slip in slips]              # gives [1, 2, 3]
[number_of(slip.order) % 4 for slip in slips]    # gives [3, 0, 3]
```

In the first line, the two slips about Das end up in lanes 1 and 3. In the second line, both are in lane 3.

```task
same-lane
```

## Nobody overtakes at the door

There's a second place where the order can break, and it's easy to miss. If the stream refuses an event, your relay leaves it and goes on with the next. Then "cancelled" goes out now, and "placed" follows a bit later.

So if one fails, stop. The next run begins with the same event again.

```python
def deliver(slips, refused):
    arrived = []
    for slip in slips:
        if slip in refused:
            break
        arrived.append(slip)
    return arrived

deliver(["booked", "cancelled"], refused=["booked"])    # gives []
```

```task
dont-overtake
```

## The slip that nobody can read

Now that lanes stay in line, there's a new danger. One event is broken: a dish has a name that the kitchen's tablet can't show. The reader fails, tries again, and fails again. Everybody behind it waits.

```scene
unreadable
```

In the last run, this took 241 seconds. That's how long it took until a person had come and removed the broken events.

So give every event a few tries, because the reason may be something that passes. After that, put it aside, and go on. In your code, that's `tx.park(event)`. Many systems call this place a **dead letter queue**.

`self.kitchen.count_try(event)` counts one more failed try and tells you how many there were, also after a crash.

```python
kitchen, box = Kitchen(), []
slip = Event(5, "a slip with a coffee stain", "booked")

results = []
for _ in range(3):
    if kitchen.count_try(slip) < 3:
        results.append("try again later")
    else:
        results.append("into the box")
results    # gives ["try again later", "try again later", "into the box"]
```

Parking isn't the end. Somebody has to look into the box, or you've only found a tidy way to lose orders. So a parked event should always ring a bell somewhere.

```task
park-it
```

## What real systems add

You don't have to write the relay yourself. There are tools, for example Debezium, that read the database's own log and send every new row of the outbox to a stream like Kafka. (It's the log from module 1. It has another use here.)

The list of numbers doesn't have to grow for ever either. It's enough to keep the ones from the last few days, as long as no copy can be older than that.

And there's one thing that no numbers can repair: an effect **outside** your database. If the kitchen's program sends a text message and then crashes before its commit, the message is out, and it will be sent again. For that, the other side has to know the number too.
