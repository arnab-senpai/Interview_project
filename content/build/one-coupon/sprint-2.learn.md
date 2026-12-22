No checkout leaves half of itself behind any more. But 62 coupons were used twice, so that problem is still there. The notepad has even made it a bit worse, because others now find out later that a coupon is taken.

## Take the line for yourself

The bakery buys magnets. Whoever wants to change a line on the board puts a magnet on it first, **before looking**.

```scene
magnets
```

In a database, the magnet is called a **lock**. While you have it, nobody else can read or change that row.

Imran doesn't have to know what Tara is doing. He sees the magnet, and waits. In our code, `raise Wait()` says so. The app then tries the same step again a few milliseconds later.

```python
magnets = {"chocolate": "Tara"}

def take(who, cake):
    if magnets.get(cake, who) != who:
        raise Wait()
    magnets[cake] = who

take("Tara", "chocolate")      # it's hers already, so that's fine
take("Imran", "lemon")         # nobody has this one
try:
    take("Imran", "chocolate")
    answer = "taken"
except Wait:
    answer = "has to wait"
answer    # gives "has to wait"
```

`magnets.get(cake, who)` is a small trick: if there's no magnet, it answers with your own name, and then the comparison is fine.

```task
take-the-lock
```

## Lock before you look

A lock only helps if it's there **before** the first look. If both look first and lock later, both have already seen "free", and the lock comes too late.

So `read` takes the lock as its first step. `write` does it too, because you can also write a row that you never read.

```task
lock-first
```

## Give it back at the end

Keep all your locks until the checkout is over, and then give them back together. Not earlier: if Tara took her magnet away before her commit, Imran would still see the old line.

The end can be a commit or a cancel. Forgetting the second one is a classic mistake. Then a row stays locked for ever, by somebody who left long ago.

```python
magnets = {"chocolate": "Tara", "lemon": "Imran", "order 7": "Tara"}
hers = [cake for cake, who in magnets.items() if who == "Tara"]
for cake in hers:
    del magnets[cake]
magnets    # gives {"lemon": "Imran"}
```

The list `hers` is made first, because Python doesn't let you delete from a dictionary while you're going through it.

```task
give-it-back
```

## When two wait for each other

Tara has the chocolate cake and also wants the lemon cake. Imran has the lemon cake and also wants the chocolate cake. Now both wait, and neither will ever let go. This is a **deadlock**.

There are two cures. If everybody takes their locks in the same order, for example from A to Z, it can't happen. That's how it is in our evening run. And real databases notice the circle, and cancel one of the two, who has to start again.
