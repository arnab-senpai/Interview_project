With waves, the slow rule hit 4 servers instead of 40. But look who stopped it: a person, after an alarm. And one bad change went everywhere, because nobody noticed it at all.

Here's why. If one of 40 servers fails all the time, that's only 2 or 3% of all requests. In the numbers for the whole system, it **drowns**.

## Ask the right room

Hugo's guests write down in the evening how they liked their stay. If he reads all 40 together, everything looks good. He has to look at **the room with the new lock**.

```scene
look-at-the-canary
```

Your fleet can do that. `health(names, since)` adds up the requests and the errors of some servers, since a certain minute:

```python
hotel = Fleet(4)
hotel.measured["server 1"] = [(0, 50, 30), (1, 50, 40)]    # minute, requests, errors
hotel.measured["server 2"] = [(0, 50, 0), (1, 50, 1)]

hotel.health(["server 1"], 0).rate                         # gives 0.7
hotel.health(["server 1", "server 2"], 0).rate             # gives 0.355
hotel.health(["server 2"], 1).errors                       # gives 1
```

```task
judge-it
```

## Keep the old lock

When the new lock is bad, there's no time to repair it. The guest stands in front of the door. Hugo puts the **old lock** back, and thinks about the reason tomorrow.

```scene
put-it-back
```

That's called a **rollback**. It only works if you still have the old version, and if you know which one it was. Your class keeps it in `self.old`.

```python
doors = {"room 1": "new", "room 2": "new", "room 3": "old"}

for room in ["room 1", "room 2"]:
    doors[room] = "old"

set(doors.values())    # gives {"old"}
```

```task
put-back
```

## Don't wait for a person

Now put the two together. Each minute, first look, and only then think about the next wave. A program does that at 3 am as well as at noon, and it doesn't hope that the problem goes away.

```task
first-judge
```
