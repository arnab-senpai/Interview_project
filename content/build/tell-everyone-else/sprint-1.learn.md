Your class `Messenger` has all three parts of the journey. `save` runs in the order service, `consume` runs in the kitchen, and `relay` in between is still empty. Each of them can crash at any moment.

First, no news may get lost on the way out.

## The carbon copy

Rosa can't write and climb the stairs at the same time. But she can put a sheet of carbon paper under her page:

```scene
carbon-copy
```

Now there's a single action, and it does both: the book and the slip in the out-tray are written with **one stroke**. If the phone rings, the slip lies there and waits.

In our database, the out-tray is another table, called the **outbox**. Since it's in the same database as the orders, one transaction covers both. With `begin`, you start a transaction, and nothing happens until `commit`:

```python
practice = Shop()
tx = practice.begin()
tx.set_order("Mr Das, 10:00", "booked")
tx.add_event("Mr Das, 10:00", "booked")
before = len(practice.orders), len(practice.outbox)
tx.commit()
before                                          # gives (0, 0)
len(practice.orders), len(practice.outbox)      # gives (1, 1)
```

`add_event` also gives each event the next number: 1, 2, 3 and so on. You'll need it soon.

```task
use-the-outbox
```

## Somebody has to carry the slips

Tim comes by every few minutes, takes the slips from the tray, and brings them upstairs. In our system, that's the **relay**. It runs again and again, and moves events from the outbox to the stream.

There are two steps for each slip: deliver it, and tick it off. Which one comes first? Think about what happens if Tim trips in between.

- Tick off first: the slip is never delivered, and nobody knows. It's **lost**.
- Deliver first: he finds it in the tray again, and delivers it a second time. It's **doubled**.

Doubled is annoying, but you can repair it. Lost is lost. So deliver first.

```python
tray, upstairs = ["Das 10:00", "Rao 10:30"], []

for slip in list(tray):
    upstairs.append(slip)    # 1. deliver
    tray.remove(slip)        # 2. only then tick off

upstairs    # gives ["Das 10:00", "Rao 10:30"]
```

The stream may also refuse an event for a moment, with `Failed`. Then leave this one in the outbox and go on. The next run tries it again.

```task
carry-the-slips
```
