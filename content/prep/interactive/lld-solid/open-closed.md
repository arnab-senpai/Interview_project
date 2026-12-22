`Fees` looks harmless today:

```python
if vehicle == "bike":
    return 20 * hours
elif vehicle == "car":
    return 50 * hours
```

Last month it had two branches. This month someone added trucks and, by mistake, changed the price of bikes. The code for bikes had been fine for a year. It broke because somebody had to **open the class** to add something else.

## The idea: a power strip

To use a new lamp, you don't open the wall and solder. You plug it in. The strip was made once and is closed. It's open to anything with the right plug.

Here the strip is a **dict**. The plug is one method: `fee(hours)`.

There's no example this time. You did the same with bulbs and channels in the last lesson.

```task
rate-objects
```

```task
free-first-hour
```
