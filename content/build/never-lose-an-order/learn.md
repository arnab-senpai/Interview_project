You don't need to know anything about disks to follow this. We'll start in a restaurant, then swap in the real parts.

## Picture a restaurant

A waiter takes orders. There are three places an order can be: in the waiter's **head**, on the **whiteboard** by the kitchen, or in the **ink ledger** in the office.

The whiteboard is quick, but it gets wiped. The ledger takes a walk to the office, but nothing written there is ever wiped.

```scene
restaurant
```

The waiter wasn't lazy or careless. They made one mistake: they said "your order is in" when it was only on the whiteboard.

## Now the real parts

A computer has the same three places.

| In the restaurant | In the computer | What a power cut does |
| --- | --- | --- |
| The waiter's head | The program's own memory | Wipes it |
| The whiteboard | The system's memory, also called the **cache** | Wipes it |
| The ink ledger | The disk | Leaves it alone |

The surprise is the middle one. When a program saves to a file, the text goes to the system's memory first. The system copies it to the disk later, when it has time. It does this because memory is fast and the disk is slow.

So "I saved the file" usually means "it's on the whiteboard".

```scene
real-parts
```

## Read the code from that night

Here is the code that ran. The last three lines matter most.

```ticket
```

1. `self.orders[order_id] = amount` keeps the order in the program's memory. That's the waiter's head.
2. `self.disk.append(...)` adds a line to the file. It comes back at once, because the text is only in the system's memory. That's the whiteboard.
3. `self.confirm(order_id)` tells the customer "Order placed".

Nothing between lines 2 and 3 waits for the disk. **The promise is made one step too early.**
