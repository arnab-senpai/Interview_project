Every sale is on the right day now. But when 28 of 30 days were final, their number still changed afterwards.

## When is a day complete?

On Tuesday morning, Greta wants to print Monday's number in the newsletter. Has every card arrived?

```scene
how-long-to-wait
```

She'll never know for sure. But she knows how long the post usually takes. So she makes a rule: when I get cards from Thursday, I assume that all cards from Monday are here.

In a program, this line is called the **watermark**: "everything before this time has probably arrived". It's the newest time you've seen, minus some time to wait. It moves forward with the sales, and a day is final when the watermark has passed its end.

```python
newest, wait = 26.0, 3       # the newest card is from 2 am on day 2
newest - wait                # gives 23.0
newest - wait >= end_of(1)   # gives False
28.0 - wait >= end_of(1)     # gives True
```

How long should you wait? With a short time, the number is ready early, and more sales come too late. With a long time, it's the other way round. You choose, and you'll see both in a table at the end.

```task
wait-a-little
```

## A card that's too late

A card from Monday comes on Friday. The newsletter is printed. Greta has three choices:

- Throw the card away. Then the storks are **lost**.
- Change Monday's number. Then it's not the one in the newsletter, and **nobody knows** why.
- Leave the number alone, and make a second list: "came later".

```scene
came-later
```

The third one is honest. The printed number stays as it was, nothing is lost, and everybody can see how much was missing.

```python
printed, later = {"Monday": 7}, {}
closed = {"Monday"}

for day, storks in [("Tuesday", 3), ("Monday", 2)]:
    book = later if day in closed else printed
    book[day] = book.get(day, 0) + storks

printed    # gives {"Monday": 7, "Tuesday": 3}
later      # gives {"Monday": 2}
```

```task
list-the-late
```
