Somebody now knows within seconds what's broken. But the customers still see an error, even if it's only the tips. Knowing isn't enough.

## Can the party go on without it?

Selma goes through her list again, and asks one question for each line: **what if this one doesn't come?**

```scene
no-band
```

Without the grill, there's no party. Without the band, it's a quieter one. This is called **graceful degradation**: you lose a little, and not everything.

In code, it's a `try` around the thing you can do without:

```python
def party(band_is_here):
    evening = ["food", "drinks"]
    try:
        if not band_is_here:
            raise Failed("band")
        evening.append("music")
    except Failed:
        pass    # a party without music
    return evening

party(True)     # gives ["food", "drinks", "music"]
party(False)    # gives ["food", "drinks"]
```

Do this only where you have thought about it. The same `pass` around the payment would give away free food.

```task
without-tips
```

## Stop calling

The band doesn't answer. If Selma tries again for every guest who asks, and waits five minutes each time, she does nothing else all evening. So after a few attempts, she stops for a while.

```scene
stop-calling
```

This is a **circuit breaker**. The name comes from the box in your cellar: it cuts the power before the cable burns. It needs two things. The first one is a counter of failures **in a row**, and one success sets it back to 0:

```python
def longest_silence(calls):
    in_a_row, longest = 0, 0
    for worked in calls:
        in_a_row = 0 if worked else in_a_row + 1
        longest = max(longest, in_a_row)
    return longest

longest_silence([False, False, True, False])     # gives 2
longest_silence([False, False, False, False])    # gives 4
```

```task
count-in-a-row
```

## Then ask again

The second thing is a time: "don't ask before 7:30". Until then, the answer is "no" at once, and nobody waits.

```python
not_before = {"band": 30}     # minutes after 7

18 < not_before.get("band", 0)     # gives True
31 < not_before.get("band", 0)     # gives False
18 < not_before.get("grill", 0)    # gives False
```

After the rest, the next call goes through as a test. If it fails, the counter is still high, so the part gets another rest right away. If it works, everything is back to normal, and nobody had to press a button.

We've added one line to `alarm` for you: a part that rests is a broken part, so it stays on the list. Otherwise, the alarm would go quiet just because we stopped asking.

```task
give-it-a-rest
```
