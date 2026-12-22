**The task:** "Design the booking part of a cinema app. People choose seats and pay. Two people must never get the same seat."

You ask, and find out:

- They book 1 to 10 seats at once, for one show.
- "If one of four seats is gone, do they get the other three?" **"No. All or nothing.** Friends want to sit together."
- Paying takes a few minutes. A payment company does it.

The obvious way: look if the seats are free, let them pay, write the seats down. But between looking and writing there are **minutes**. Somebody else sees the same free seat, and pays, too.

## The idea: put your jacket on it

In a cinema without numbers, you put your jacket on a seat before you go for popcorn. The seat isn't paid for, and it isn't yours yet. But everybody sees: **taken for now**.

So there are two short steps, with the payment in between:

1. **Hold** the seats.
2. **Confirm** when the money is there.

## Watch somebody choose books

```replay
book-pile
```

## Now the seats

`self.seats` says for each seat who has it: `None` if it's free, or a `Hold`. A hold has a `number`, a `user`, its `seats`, and `paid`, which is `False` at first.

```task
all-or-nothing
```

```task
confirm
```
