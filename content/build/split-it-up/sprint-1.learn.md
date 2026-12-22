Your store now gets a list of four machines, in `self.machines`. Each one can `add` an order, `find` a customer's orders, and tell its `size`.

## From a name to a machine

The guests had a number on their ticket. Customers have a name. So make a number out of it first.

`number_of(text)` does that. It mixes the letters into a big number, and it always gives the same number for the same name. Such a function is called a **hash function**.

```python
counters = ["door", "stairs", "bar", "garden"]

number_of("Rao")                # gives 3870010143
number_of("Rao") % 4            # gives 3
counters[number_of("Rao") % 4]  # gives "garden"
```

`% 4` is the rest after dividing by 4. It's always 0, 1, 2 or 3, so it always fits one of four counters.

Why not simply use the first letter? Because many names start with S and few with X. The big number has no favourites.

```task
pick-a-machine
```

## Use the rule twice

The rule is worth nothing if only one side follows it. Whoever puts something away and whoever looks for it must end up at the same place.

```python
coats = [[], [], [], []]

def hand_in(guest, coat):
    coats[number_of(guest) % 4].append((guest, coat))

def look_for(guest):
    return [coat for who, coat in coats[number_of(guest) % 4] if who == guest]

hand_in("Das", "blue coat")
hand_in("Roy", "raincoat")
look_for("Das")    # gives ["blue coat"]
```

```task
save-and-find
```

## When you have to ask everybody

Some questions aren't about one customer. "How many orders are there in all?" No machine knows the answer any more.

```scene
ask-everyone
```

This is called **scatter and gather**: send the question to all, and put the answers together. It works, but you are as slow as the slowest machine, and every machine is busy with every such question. It's fine for a report. It's a bad idea for something that each customer does all day.

```task
ask-all
```
