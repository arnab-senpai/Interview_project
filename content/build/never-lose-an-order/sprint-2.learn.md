Sprint 1 showed you what goes wrong. There are three small problems, and each has its own small fix. We'll take them one at a time.

## Fix 1: add a line, don't rewrite the file

Sprint 1 replaced the whole file for every order. If the power fails halfway through, **every** order in the file is damaged, even old ones.

The fix is to write like a shopkeeper with a paper roll: add each order at the end, and never touch what's above it.

```scene
rewrite-or-add
```

A file you only add to is called an **append-only log**.

## Fix 2: wait for the disk, then tell the customer

`self.disk.sync()` is the walk to the office with the ink ledger. It copies everything to the disk, and it **doesn't come back until that's done**. So the order of the calls is the whole trick:

```scene
sync-first
```

If the power fails before the sync, the order is lost, but nobody was told it was placed. The customer sees an error and tries again. That's annoying, and it isn't a broken promise.

In real programs this call is `os.fsync()` in Python and `FileChannel.force()` in Java.

## Fix 3: notice half a line

One danger is left. The power can fail while a line is being written, and half a line can look like a real order.

```scene
half-line
```

The extra piece at the end is a **checksum**: a short code worked out from the rest of the line. If any letter is missing or different, the code doesn't match.

```python
checksum("o7,250")    # gives "1282abd8"
checksum("o7,25")     # gives "3a28f84f"
```

## Python you'll need

Splitting the checksum off the end of a line takes one call. `rpartition(",")` cuts at the **last** comma:

```python
"o7,250,1282abd8".rpartition(",")    # gives ("o7,250", ",", "1282abd8")
"o7,25".rpartition(",")              # gives ("o7", ",", "25")
```

So a reader looks like this. It's the pattern you'll use in `__init__`:

```python
def good_records(text):
    good = []
    for line in text.splitlines():
        record, _, check = line.rpartition(",")
        if check == checksum(record):    # half a line fails here
            good.append(record)
    return good
```

These three fixes together are how PostgreSQL, MySQL and most other databases protect your data. They call it a **write-ahead log**.
