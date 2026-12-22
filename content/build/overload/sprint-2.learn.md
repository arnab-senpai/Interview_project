The app is polite now. But after the ten slow seconds, customers still got errors for another 24 seconds. For that, look at the other half: the order service.

## Work that nobody needs

When the phone is busy, parents can leave a message. Ines writes each one on a slip, and calls back, one after the other. School starts at 8.

```scene
old-slips
```

Calling back at 8:20 doesn't help anybody. It even does harm, because those minutes are missing for the parents who are still waiting.

Every request in our line has a `deadline`. After this time, the app has stopped waiting. So before a worker starts, it looks at the clock:

```python
slips = deque([("Kofi", 480), ("Lea", 480), ("Marta", 540)])   # answer needed by minute...
now, called = 500, []

while slips:
    who, deadline = slips.popleft()
    if deadline > now:
        called.append(who)

called    # gives ["Marta"]
```

```task
skip-the-old
```

## A line that's too long

That's not enough. Imagine that a hundred slips lie there, and all are still in time. Ines starts at the top. By the time she gets to a slip, it's almost 8, and while she's dialling, it's too late. She skips a few, and the next one is again **just** about to expire.

```scene
short-line
```

If more comes in than you can do, some will get nothing. You can't change that. But you can choose **when they hear it**: at once, or after a long wait for nothing. And if the line is short, those who are in it get their answer in time.

How long may it be? Our service does 40 requests per second. With 20 in the line, the last one waits half a second. That's well below the two seconds that the app is ready to wait.

```python
waiting = deque(["Kofi", "Lea", "Marta"])
len(waiting) < 5    # gives True
len(waiting) < 3    # gives False
```

Saying no early is called **load shedding**.

```task
keep-it-short
```
