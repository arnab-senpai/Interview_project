On day 20, finance finds out that tips were counted as revenue. Tips belong to the riders. The rule has to change, **also for the days before**.

If you only change the rule, the old days keep their tips, and the new days don't have any. You'd have two kinds of numbers in one report, and nobody can see the border between them.

## Keep the cards

Greta has the same problem. The club decides that young birds in the nest shouldn't count. Her list only says "Monday: 7". How many of them were young? The list can't tell her.

But she has never thrown a card away.

```scene
box-of-cards
```

That's an important idea. The cards are the **facts**, and they never change. The list is only **made from** them. If the list is wrong, make a new one.

Our facts are in the `Log`: every sale that has ever arrived, in the order in which they came. `read(start, count)` gives you some of them:

```python
box = Log()
box.sales = ["card 1", "card 2", "card 3"]
box.read(0, 2)    # gives ["card 1", "card 2"]
box.read(2, 2)    # gives ["card 3"]
box.read(3, 2)    # gives []
```

## A second list beside the first

Counting everything again takes a while. If Greta wiped out the old list first, nobody could look up a number until she's done. So she takes a **new sheet**, and leaves the old one on the wall.

```scene
second-list
```

```task
begin-again
```

## Catch up

Now go through the box from the beginning, some cards at a time. Remember how many you've done. Meanwhile new cards arrive, and they go into the box as well. So you're finished when you ask for more, and there's nothing left.

```python
box = Log()
box.sales = [4, 2, 5]
sheet, done = 0, 0

for turn in range(4):
    cards = box.read(done, 2)
    sheet += sum(cards)
    done += len(cards)
    if turn == 0:
        box.sales.append(1)    # a new card arrives

sheet, done    # gives (12, 4)
```

Nothing is counted twice, because the second sheet starts empty. If it crashes halfway, throw it away and begin again. That's why it's safe to do this as often as you like.

```task
catch-up
```

## Say what has changed

The new sheet goes on the wall. But people have already used the old numbers. So before you swap, compare the two, and write down each final day whose number is different: the day, the old number, and the new one.

```python
old, new = {"Monday": 7, "Tuesday": 3}, {"Monday": 5, "Tuesday": 3}
[(day, old[day], new[day]) for day in old if old[day] != new[day]]    # gives [("Monday", 7, 5)]
```

Then nobody has to ask why a number is different today. A number may change, but never **silently**.

```task
tell-them
```
