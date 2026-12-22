Finding is fast now, and saving is far too slow. For each new order, half of the sorted file is written again on average.

The trick is to stop squeezing single orders into a big sorted file. Collect new orders, sort them while they're in your hands, and put them down as one small sorted file.

## Think of a library

A librarian doesn't walk to the shelves for every returned book. Books go on a trolley. When the trolley is full, they're sorted and put away as one box.

```scene
trolley
```

Three things are worth noticing:

- Sorting happens **in memory**, where it's nearly free.
- A box is written **once** and never changed again.
- To find a book, you look in every box, and on the trolley.

In a database, the trolley is called a **memtable**, and a box is a **run** or an **SSTable** ("sorted string table").

## First, the trolley

`self.fresh` is your trolley: a list in memory. A power cut would empty it, so every order also goes in the log, exactly as in the last module. That line is already there.

```task
keep-fresh
```

## Then, the boxes

`self.files.write(name, rows)` writes a whole new file from start to end. That's quick, about 0.05 ms for each page, because the disk never has to jump around.

Every run needs its own name. `self.made` counts how many were ever written, so the next one is never confused with an old one.

```python
made = 1
f"run-{made}"    # gives "run-1"
```

```task
write-runs
```

## Now find has more places to look

Each run is a small sorted file, so your code from sprint 1 still works on each of them. It's in the editor as `find_in(name, customer)`.

Go through the runs from oldest to newest, and end with memory. Then the customer's orders come out oldest first by themselves.

```task
look-everywhere
```

After a restart, a real store would read the log back into `self.fresh`, as you did in the last module. We leave that out here, to keep the code short.
