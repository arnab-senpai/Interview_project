A worker without a majority can't become the leader any more. But look at the third row of the run: 485 riders were paid twice, because the **old** leader was cut off. The others voted for a new one, and the old one never got the message.

## A promise with an end

You can't tell the old leader to stop, because you can't reach it. So it must stop **by itself**. That works if everybody has agreed on it in advance.

```scene
until-sunday
```

Such a permission with an end is called a **lease**, like the lease of a flat. Two sides promise something:

- **The leader:** I stop when my time is over, unless a majority has given me more.
- **The voters:** until then, I vote for nobody else.

## The voters' side

A vote is now also a promise. The worker remembers whom it voted for in `self.leader`, and until when in `self.promised`. While the promise lasts, everybody else gets a no.

The leader itself may ask again, with the **same number**. It gets a yes, and the promise starts anew. That's how it extends its lease.

```python
class Neighbour:
    def __init__(self):
        self.sitter, self.until = None, 0

    def agree(self, who, day):
        if who != self.sitter and day < self.until:
            return False    # I've promised it to somebody else
        self.sitter, self.until = who, day + 7
        return True

noor = Neighbour()
answers = [noor.agree("Lata", 1), noor.agree("Ben", 5), noor.agree("Ben", 8)]
answers      # gives [True, False, True]
noor.until   # gives 15
```

In your code, there are both rules: the promise from here, and the number from sprint 1.

```task
promise
```

## The leader's side

The system calls `renew` once a second on the leader. It asks everybody again, with the number it already has. With a majority, it may go on for another `LEASE` seconds. Without one, nothing happens, and the time runs out.

```task
renew
```

## Stop in time

Before each payment, the system asks `in_charge`. It's not enough any more that you were once elected. Your lease must still be running.

Who has to stop first, the leader or the promise? The leader. Otherwise there would be a moment with two of them.

```bars
who-stops-first
```

It works out if both count from the moment when the leader **asked**: the answer always comes later than the question. We compare only lengths of time, so the clocks don't have to show the same hour. They just have to run at about the same speed. Real systems leave a few seconds between the two for that.

```task
stop-in-time
```
