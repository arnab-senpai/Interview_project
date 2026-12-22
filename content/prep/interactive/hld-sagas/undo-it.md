**Sunday evening.** A restaurant closes its kitchen early and declines 140 orders. For each one, ₹320 is held on the customer's card, for up to **seven days**. And the dishes are still reserved, so other people read "sold out".

An order goes through several services, and each has its own database:

1. The **menu** reserves the dish.
2. **Payments** holds the money.
3. The **restaurant** says yes or no.

In one database, a transaction would undo everything by itself. Across three there's no such thing. One of them isn't even yours: the payment company's.

## Watch somebody plan a trip

```replay
trip
```

Nobody turned back time here. The hotel was really booked, and then really **cancelled**. A new action takes back what an earlier one did.

That's a **saga**: small steps, and for each one a way to take it back.

## Now the order

Each service has two methods: `do(order)` and `undo(order)`. If a service can't do its step, `do` raises `No`.

The trip wrote every case out by hand. You write it so that it works for **any** list of steps.

```task
forward
```

```task
backward
```

```task
try-again
```

## The same Sunday, step by step

```scene
order-saga
```
