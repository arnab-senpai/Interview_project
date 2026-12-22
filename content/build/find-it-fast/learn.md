You don't need to know how a database works to follow this. We'll start with a shoebox of receipts, then swap in the real parts.

## Picture a shoebox

A small restaurant keeps its receipts in a shoebox. A new one always goes at the back. That makes saving quick, and it makes finding slow.

```scene
shoebox
```

The receipts in the folder are the same receipts. The only difference is their **order**. In a sorted folder, every look tells you which half you can forget.

## Now the real parts

A disk doesn't hand over one order at a time. It hands over a whole **page**, and fetching a page from somewhere in a file takes about 1 ms here. So the question is never "how many orders do we need?". It is "**how many pages do we have to fetch?**".

Our orders are in the shoebox: one file, in the order they arrived.

```scene
every-page
```

Meera has three orders, and we fetched every page we have. The code can't stop early, because any page could hold another one.

## Why it gets worse every month

Each page is quick. There are just more of them every day.

```bars
more-orders
```

Nothing broke, and nobody changed the code. **The work grew with the number of orders, not with what the customer asked for.**
