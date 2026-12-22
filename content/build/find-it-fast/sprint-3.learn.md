Saving is fast again. But every 500 orders add one more run, and `find` has to look in all of them. After 20,000 orders that's 40 runs, with about 7 pages fetched in each.

There are two ways to fetch less: **fewer pages in each run**, and **fewer runs**. You need both.

## Fewer pages: put up signs

A dictionary prints the first word of each page at the top, so you can find the page without reading it. You can do the same. A run never changes, so you can remember the first customer of each page when you write it.

```scene
signs
```

The signs are tiny: one name for each page. So they fit in memory, even when the orders don't.

```python
rows = ["biryani", "chai", "dosa", "idli", "naan"]
[rows[i] for i in range(0, len(rows), 2)]    # gives ["biryani", "dosa", "naan"]
```

```task
write-signs
```

`bisect_left(signs, x)` does the halving for you, in a list. It gives the first place whose sign is not before `x`. The page **before** that one can still end with `x`, so step back one page:

```python
bisect_left(["biryani", "dosa", "naan"], "idli")       # gives 2
bisect_left(["biryani", "dosa", "naan"], "idli") - 1   # gives 1
```

```task
use-signs
```

## Fewer runs: merge them

Two sorted piles are easy to turn into one. Look only at the top of each pile, and take the smaller one. Then look again.

```scene
two-piles
```

`heapq.merge(a, b)` does exactly this, for as many piles as you give it. Each file is read once from start to end and the new one is written once, which is the quick way to use a disk.

```python
list(heapq.merge(["chai", "idli"], ["dosa", "naan"], ["biryani"]))    # gives ["biryani", "chai", "dosa", "idli", "naan"]
piles = [["chai"], ["biryani"]]
list(heapq.merge(*piles))                                             # gives ["biryani", "chai"]
```

The `*` hands over every pile in the list. Write the new file first, and delete the old ones only after that. If the power fails in between, nothing is lost.

```task
merge-runs
```

## The other way: a B-tree

What you've built is a **log-structured merge tree**, or LSM tree. Cassandra and RocksDB work this way.

PostgreSQL and MySQL usually keep an index as a **B-tree** instead. It is one sorted file that is changed in place. Pages keep some free room, so a new row rarely moves the others, and a full page is split in two. Above the pages sit signs, and above those, signs for the signs. You already know both ideas. A B-tree finds a row in very few steps, and pays a little on every write. An LSM tree makes writing cheap, and pays later, when it merges.
