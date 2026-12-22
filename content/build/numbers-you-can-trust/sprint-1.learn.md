Your class `Report` gets every sale once, with `add(sale)`. It adds the amount to the total of a day. First, let it be the right day.

## Read the date on the card

Greta changes one thing. She no longer looks at the day on which the postman comes. She looks at the date that's written on the card.

```scene
date-on-the-card
```

In code, it's only the question of which time you use. Here are two of the club's cards. `written` and `came` are hours since the start of day 1, as in your program:

```python
cards = [{"written": 9.0, "came": 30.0, "storks": 4}, {"written": 31.0, "came": 33.0, "storks": 2}]
by_post, by_date = {}, {}

for card in cards:
    day = day_of(card["came"])
    by_post[day] = by_post.get(day, 0) + card["storks"]
    day = day_of(card["written"])
    by_date[day] = by_date.get(day, 0) + card["storks"]

by_post    # gives {2: 6}
by_date    # gives {1: 4, 2: 2}
```

```task
the-right-day
```

## A card from the future

Now you trust a clock that isn't yours. On most phones it's right. But some people set it by hand, and a few are wrong by days.

```scene
card-from-tomorrow
```

One such sale does more harm than you'd think. It goes to a day that hasn't come yet. And your report also remembers the **newest time** it has seen, to know if a day is over. A single sale from the future closes today, tomorrow and the day after.

You can't tell if a clock is behind. But nothing can arrive **before** it has happened. So if the phone's time is later than the arrival, the phone is wrong, and the arrival time is the better guess.

```python
written, came = 80.0, 33.0
min(written, came)    # gives 33.0
```

```task
a-clock-ahead
```
