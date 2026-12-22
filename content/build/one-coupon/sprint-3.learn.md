All coupons are right, and somebody waited **4.6 seconds**. Who was in the way? It wasn't another customer. It was the evening report. It reads every row, so it locked every coupon, one after the other, and kept them all to the end.

A report only wants to look. Why should anybody have to wait for that?

## Take a photo

```scene
the-photo
```

The photo shows the board as it was at **one moment**. It doesn't matter how long you look at it, and you're in nobody's way. That's called a **snapshot**.

A database can't copy all its rows each time somebody starts. It does something smarter: it never overwrites. Each commit gets a number, and every row keeps its old values with the number of the commit that wrote them.

```python
chocolate = [(0, "free"), (4, "for Mrs Rao"), (9, "sold")]

chocolate.append((12, "free"))    # commit 12 brings a new cake
chocolate[-1]                     # gives (12, "free")
```

The numbers only ever go up, so the newest value is always the last one. `Tx(self.number)` remembers the number at the moment when a customer begins, in `tx.start`. That's the photo: a single number.

```task
add-a-version
```

## Look at the old value

A customer who began at commit 7 wants to see the board as it was then. So go through the values from the newest to the oldest, and take the first one that isn't too new:

```python
chocolate = [(0, "free"), (4, "for Mrs Rao"), (9, "sold")]

def as_of(start):
    for number, value in reversed(chocolate):
        if number <= start:
            return value

as_of(7)    # gives "for Mrs Rao"
as_of(9)    # gives "sold"
```

If a row was created after your photo, there's no such value. For you, the row doesn't exist, and the answer is `None`.

```task
read-the-photo
```

## Check before you commit

The report is happy now. But for the coupon, the old problem is back: Meera and Dev both have a photo that says "free".

So check at the end. Before you change the board, compare it with your photo. Is every line that you **relied on** still the same?

```scene
check-the-photo
```

If something has changed, you throw your notes away and start again with a new photo. This time you see that the cake is gone. Locks assume the worst and make everybody wait. This way hopes for the best and checks afterwards. It's called **optimistic**.

```python
chocolate = [(0, "free"), (4, "for Mrs Rao")]
imrans_photo = 3
chocolate[-1][0] > imrans_photo    # gives True
```

The newest number is 4, and Imran's photo is from 3. So somebody was quicker.

```task
has-it-changed
```

## Say no, but not to readers

Now use the check in `commit`. If something has changed, return `False`, and the app starts the checkout again.

But leave out those who only looked. The report has nothing to write. Its numbers belong together, because they are all from the same moment. If you also refused the report, it would never finish at dinner time, because something always changes.

```task
refuse-a-late-commit
```

## Which one is better?

It depends on how often two people really want the same row.

```bars
forty-people
```

A family coupon is wanted by two people, and most evenings not even at the same time. Checking afterwards costs nearly nothing there. But if everybody wants **one** row, all of them do their work, one wins, and the rest start again. Then it's better to stand in line.

For such a simple case, there's an even shorter way. Let the database look and write in a single step:

`UPDATE coupons SET state = 'used' WHERE id = 17 AND state = 'free'`

The gap is gone, because there's nothing in between. The answer tells you if a row was changed. Use this whenever the rule fits into one line, and a transaction when it doesn't.

## What real systems add

Old values would fill the disk, so a database cleans up those that no open transaction can still see. That's why a transaction that somebody forgot to close can make a whole database slow: nothing newer than its photo may be thrown away.

And be careful with the names. Most databases check **less** than yours does, unless you ask for more. The strictest level is called **serializable**: the result is as if everybody had come one after the other. You have just built that one.
