Thali has grown. It takes 10 million orders a day now, and they fill **11 terabytes a year**. The team wants no database to be bigger than 2 TB, because a backup of that size can be restored within an hour.

Copies don't help here, because each copy has **everything**. So the orders have to be split: a part here, a part there. That's called **sharding**, and each part is a **shard**.

## The idea: a library with eight houses

A library is full, so its books move into eight houses. If they're split by author, everything by one author is in **one** house. But if you want everything from 2019, you have to go to all eight.

Whichever way you split, one question gets easy and another gets hard. So look at the questions first.

- **Customers** open "My orders": by far the most common one.
- **Restaurants** look at their live orders, every few seconds.
- And in two years there will be a **ninth** database.

## See what a wrong split costs

```scene
scatter-gather
```

If each database is slow once in a hundred times, then a question to all eight is slow about **eight** times in a hundred. You always wait for the slowest.

The numbers beside this text are for eight databases, with made-up but realistic shares: Mumbai alone has 30% of all orders.
