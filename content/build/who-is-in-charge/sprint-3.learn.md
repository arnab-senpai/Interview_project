Now the leader stops when its lease is over. Still, riders were paid twice in 72 nights, all of them nights in which the leader **froze**. How can that be? It asks `in_charge` before each payment.

```scene
frozen-hand
```

The check was right when it was made. But between the check and the payment there's a gap, and a program can stop there: the machine runs out of memory, the whole virtual machine is moved, somebody closes the laptop lid. When it wakes up, it goes on with the next line.

You can't close this gap from the inside. You could check again, but it can also freeze after the second check. You know this from module 6: **what you saw may no longer be true when you act on it.**

## Let the door decide

So somebody else has to check, at the last possible moment. It must be the one who does the change: here, the payout book.

```scene
number-on-the-door
```

The number is the one from the vote. A new leader always has a higher one. The book only needs to remember the highest number it has seen, and to refuse everything below. This is called **fencing**, and the number is a **fencing token**.

```python
class Door:
    def __init__(self):
        self.number = 0

    def enter(self, who, number):
        if number < self.number:
            raise Refused(f"{who} is too late")
        self.number = number
        return f"{who} may go in"

door = Door()
door.enter("Lata", 1)
door.enter("Ben", 2)
try:
    answer = door.enter("Lata", 1)
except Refused:
    answer = "Lata stays outside"
answer    # gives "Lata stays outside"
```

Our `Book` already does this check, if you give it a number: `book.pay(rider, who, number)`.

```task
show-your-number
```

## Show it before you look

There's one more gap, a tiny one. A new leader first reads who isn't paid yet, and then starts to pay. What if the old one wakes up **in between**? The book hasn't seen the new number yet. So it still accepts the old leader, who pays rider 7. The new one has rider 7 on its list too.

That happens in about 1 of 300 nights. You'd never find it by testing on your own computer.

The cure is a matter of order: show your number first, and then look. `book.open(number)` does both in one step. From then on, the old leader is locked out, and the list can't change behind your back.

```python
book = Book(["rider 1", "rider 2"])
book.pay("rider 1", "Lata", 1)
todo = book.open(2)
try:
    book.pay("rider 2", "Lata", 1)
    late = "paid"
except Refused:
    late = "refused"
todo, late    # gives (["rider 2"], "refused")
```

```task
lock-the-old-one-out
```

## Take no for an answer

If the book refuses you, there's a newer leader. Don't try again. Stop leading, and wait to hear from the new one.

```task
step-down
```

## Who finishes a half-done job?

In module 5, a machine that moves orders could die halfway, and somebody has to finish. Now you know how. A new leader is elected, shows its number, **looks at what has really been done**, and goes on from there. It never relies on what the old leader might have planned.

## What real systems add

You don't have to write this yourself at work, and you shouldn't. Services like etcd, ZooKeeper and Consul do the voting for you, and they have been tested against far stranger failures. They also write down each vote on disk before they answer, so that a machine doesn't forget it when it restarts. (That's module 1 again.)

What they **can't** do for you is the last sprint. Only you know what must not be done twice, and whether the thing that does it checks the number. If it can't, because it's somebody else's system, look for another way to make a second try harmless. For a bank, that's a payment ID that it accepts only once.
