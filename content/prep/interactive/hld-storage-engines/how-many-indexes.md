That was easy. So why not put an index on every column?

Because an index is a **copy**, and copies must be kept up to date. Each new order goes into the table and then into every index, each time in a different place on the disk.

## Four looks for 365 million

The database keeps an index as a **B-tree**: a tree of pages, each with about 500 entries that point to 500 more pages. So four levels are enough for 365 million orders. It opens the top page, then one below, and so on: four pages instead of 73 GB.

And a write also has to find its page, in each index.

## Three teams want something

- **Customers** open "My orders" a few hundred times a second: 20 orders, newest first. Asha has 200 in total.
- **Restaurants** look at today's orders every few seconds. A restaurant gets about 100 a day, and it has 36,500 from the last year.
- **Support** is asked about a dish a few times a month: "Who had the paneer tikka last week?" An order has three dishes on average.

Give everyone what they need, and keep the orders fast.
