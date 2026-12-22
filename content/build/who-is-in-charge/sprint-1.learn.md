Each worker runs your class `Worker`. The three can talk to each other, but every call may fail with `Failed`. When a worker hasn't heard from a leader for a few seconds, the system calls its method `stand`: "try to become the leader".

In the ticket's code, `stand` simply says yes to itself. Now the others get a say.

## Ask the others first

```scene
two-of-three
```

Two out of three is a **majority**. The trick is that there can't be two majorities at the same time: any two groups of two have at least one person in common, and that person would have to say yes twice.

So the rule for a cut-off worker is simple. If you can only reach yourself, you have one vote, and one isn't enough. You wait.

## One vote for each number

But that person **could** say yes twice, one after the other. So every new attempt gets a number, and each worker votes only **once for each number**. It also never goes back to a smaller one.

You know these numbers from module 4, where they were called terms. There, somebody else picked the leader. Now the machines do it themselves.

```python
class Neighbour:
    def __init__(self):
        self.week = 0    # the highest week I have voted for

    def agree(self, week):
        if week <= self.week:
            return False
        self.week = week
        return True

noor = Neighbour()
answers = [noor.agree(1), noor.agree(1), noor.agree(3), noor.agree(2)]
answers    # gives [True, False, True, False]
```

```task
vote-once
```

## Count the votes

Ask everybody, and count who says yes. A worker that doesn't answer is simply no vote. Don't forget your own vote, and don't cheat: you also ask yourself with the same method, because you may already have voted for somebody else.

```python
def call(name):
    if name == "Lata":
        raise Failed("Lata doesn't answer")
    return True

votes = 0
for name in ["Ben", "Noor", "Lata"]:
    try:
        if call(name):
            votes += 1
    except Failed:
        pass
votes    # gives 2
```

```task
count-votes
```

## Lead only with a majority

To stand for leader, take the next number: one more than the highest you've voted for. If at least two of the three agree, you lead with this number.

If not, do nothing. The system will ask you again a bit later. Each worker waits for a slightly different time before it stands. Otherwise all three would stand at the same moment, vote for themselves, and nobody would ever win.

```task
stand-for-leader
```
