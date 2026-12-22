No customer notices the release any more. But 20,000 rows from before are still in whole rupees. They get the new field only when somebody changes them, and most old orders never change again.

So a program has to go through the table and rewrite the old rows. This is called a **backfill**. The code in the editor already does it, in the simplest way: all rows at once.

## Why not all at once?

Suppose the day cook takes the recipe book home to rewrite all of it. Every page would be done by morning, and nobody could cook that evening.

A database has the same problem. A row that is being rewritten is locked until the whole batch is finished, and customers who need it have to wait.

```bars
one-big-batch
```

With small batches, customers get their turn in between.

```scene
a-few-pages
```

This is the same idea for the kitchen, with a list of pages and two of them at a time:

```python
pages = ["biryani", "chai", "dosa", "idli", "naan"]
done = 2
pages[done:done + 2]    # gives ["dosa", "idli"]
```

In your code, `self.table.next(after, count)` gives the next order numbers after a certain one, and an empty list at the end.

```task
one-batch
```

## Remember where you stopped

A real backfill can run for hours. Servers restart in that time, and anything in the program's memory is gone. So put the bookmark **in the book**.

`self.table.place` is stored in the database. Write the last number of each batch there. If a server dies in the middle of a batch, that batch is done again, and this does no harm: rewriting a row twice gives the same row.

```task
bookmark
```

## Don't write over somebody's change

There's a small gap between reading a row and writing it back. With thousands of customers, somebody changes their order in exactly that gap.

```scene
the-gap
```

The answer is to write only if nothing has changed since you looked. If something has, look again. The table does it in one step, with `swap(number, seen, row)`:

```python
book = Table()
book.put(1, {"cups": 2})
seen = book.get(1)
book.put(1, {"cups": 3})  # the evening cook was quicker
book.swap(1, seen, {"cups": 2, "grams": 400})  # gives False
book.get(1)  # gives {"cups": 3}
```

`swap` said no, and the evening cook's 3 cups are still there. Now read the page again and make the new one from that:

```python
seen = book.get(1)
saved = book.swap(1, seen, {"cups": 3, "grams": 600})
saved  # gives True
```

```task
swap-it
```
