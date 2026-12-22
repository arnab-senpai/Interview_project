Your store is safe now, but slow. Each order waits about 5 ms for its own sync, so one server handles about 200 orders a second. The flash sale brings 1,500.

## Think of a bus

A bus trip to town takes the same time with one passenger or with forty. Sending a bus for each passenger is slow. Letting people board and leaving **once** is fast.

A sync is the bus. It takes about 5 ms whether it carries one order or a hundred, because most of that time is spent waiting for the disk, not writing.

The time depends on the disk. This lesson uses 5 ms, which is slower than most SSDs, so the problem is easy to see. In a 2026 test, a consumer SSD took about 3 ms, a cloud network disk a little under 1 ms, and a server SSD with power-loss protection about 0.01 ms. Sharing a sync still helps with the first two, and matters much less with the last.

```bars
one-or-shared
```

So let the orders wait together, sync once, then tell everyone. This is called **group commit**. The rule from sprint 2 stays the same: nobody is told before their order is on the disk.

## Two rules for when the bus leaves

- **It's full.**
- **Someone has waited long enough.** Without this rule, a customer who orders alone at 3 am would wait forever.

Here is a bus with both rules. Its code is an example to read. You'll put the same idea in your own `OrderStore` below.

```scene
group-commit
```

## Turn your store into the bus

| The bus | Your store |
| --- | --- |
| `SEATS`, `MAX_WAIT` | `BATCH`, `MAX_WAIT_MS` |
| `board(passenger)` | `place(order_id, amount)` |
| `leave()` | `flush()`: sync once, then confirm everyone |
| `clock(waited)` | `tick(waited_ms)` |

```task
settings
```

```task
full-group
```

The rig calls `tick` when no new order is at the door, and tells you how long the first waiting order has waited.

```task
waited-enough
```
