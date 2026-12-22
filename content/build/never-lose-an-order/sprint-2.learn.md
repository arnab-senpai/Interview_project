Sprint 1 showed you what goes wrong. There are three small problems, and each has its own small fix. Read one, build it, then go to the next.

## Fix 1: add a line, don't rewrite the file

Sprint 1 replaced the whole file for every order. If the power fails halfway through, **every** order in the file is damaged, even old ones.

The fix is to write like a shopkeeper with a paper roll: add each order at the end, and never touch what's above it. A file you only add to is called an **append-only log**.

```scene
rewrite-or-add
```

```task
add-a-line
```

## Fix 2: wait for the disk, then tell the customer

`self.disk.sync()` is the walk to the office with the ink ledger. It copies everything to the disk, and it **doesn't come back until that's done**.

```scene
sync-first
```

An error is annoying, but it isn't a broken promise. In real programs this call is `os.fsync()` in Python and `FileChannel.force()` in Java.

```task
sync-then-tell
```

## Fix 3: notice half a line

One danger is left. The power can fail while a line is being written, and half a line can look like a real order.

```scene
half-line
```

The **checksum** is a short code worked out from the rest of the line. If any letter is missing or different, the code doesn't match. `rpartition(",")` cuts the line at its **last** comma, so the checksum comes off the end:

```python
checksum("o7,250")        # gives "1282abd8"
checksum("o7,25")         # gives "3a28f84f"
"a,b,c".rpartition(",")   # gives ("a,b", ",", "c")
```

```task
skip-half-a-line
```

The last two steps of the picture showed one more trap: the next order must not be glued to a broken line.

```task
close-the-line
```

These fixes together are how PostgreSQL, MySQL and most other databases protect your data. They call it a **write-ahead log**.
