You've seen which settings hold. Now build them. First, watch the cashier with their book.

## Watch the shop

```replay
till-book
```

The book is what both have in common. The cashier never phones, and whoever phones never sells.

## Now the orders

The "book" is the database. Next to the table `orders` there's a table called **`outbox`**: the letters that still have to go out. Both are in the same database, and so they fit into **one transaction**.

| Table | Columns |
|---|---|
| `orders` | `id`, `total` |
| `outbox` | `seq` (counts up by itself), `event_id`, `sent` (0 or 1) |
| `inbox` | `event_id`, only once each |
| `kitchen` | `order_id` |

```task
together
```

```task
relay
```

```task
inbox
```

## Saturday once more

```scene
outbox-relay
```
