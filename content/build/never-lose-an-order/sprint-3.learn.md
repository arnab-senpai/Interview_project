Your store is safe now, but slow. Each order waits about 5 ms for its own sync, so one server handles about 200 orders a second. The flash sale brings 1,500.

## Think of a bus

A bus trip to town takes the same time with one passenger or with forty. Sending a bus for each passenger is slow. Letting people board and leaving **once** is fast.

A sync is the bus. It takes about 5 ms whether it carries one order or a hundred, because most of that time is spent waiting for the disk, not writing.

```bars
one-or-shared
```

## Share one sync

So let the orders wait together, sync once, then tell everyone. This is called **group commit**. The rule from sprint 2 stays the same: nobody is told before their order is on the disk.

```scene
group-commit
```

## Two rules for when the bus leaves

- **It's full.** `BATCH = 20` means it leaves when 20 orders are waiting.
- **Someone has waited long enough.** `MAX_WAIT_MS = 10` means it leaves after 10 ms, even if it's nearly empty.

You need both. Without the second rule, a customer who orders alone at 3 am would wait forever.

## How that looks in code

Here is the same idea for a waiter who carries plates. Plates wait on a tray, and one trip takes the whole tray.

```python
class Tray:
    SIZE = 4

    def __init__(self, walk_to_table):
        self.walk = walk_to_table
        self.waiting = []

    def add(self, plate):
        self.waiting.append(plate)
        if len(self.waiting) >= self.SIZE:    # the tray is full
            self.go()

    def nobody_is_cooking(self):              # nothing more is coming soon
        if self.waiting:
            self.go()

    def go(self):
        self.walk(self.waiting)               # one trip for all of them
        self.waiting = []                     # start a new, empty tray
```

In your store, `add` is `place`, and `go` is a new method that syncs once and then confirms everyone who was waiting. `nobody_is_cooking` becomes `tick(waited_ms)`. The rig calls it when no new order is at the door, and tells you how long the first waiting order has waited.
