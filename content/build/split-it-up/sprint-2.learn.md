The four machines work well. Then a fifth one arrives, and 806 of 1,000 customers can't find their orders. No order was deleted. What happened?

## The rule changed its mind

```scene
fifth-counter
```

The rule divides by the number of counters. If that number changes, almost every answer changes too. In the run, 76% of the orders were suddenly on the wrong machine.

You could carry them all to the right place. But then you'd have to move most of your data each time you add one machine, just when you are short of space.

## Racks on wheels

The theatre finds a better way. It buys more racks than it will ever have counters, and puts wheels on them.

```scene
racks
```

There are two steps now, and only the second one can change:

1. Guest to rack: a fixed rule. The number of racks **never** changes.
2. Rack to counter: written on a board. The board can be changed for one rack at a time.

In our database, the racks are the **parts**, and there are 64 of them. The board is the list `self.home`: `self.home[part]` is the machine where that part lives.

```python
RACKS = 8
board = ["door", "stairs", "bar", "garden", "door", "stairs", "bar", "garden"]

rack = number_of("Nair") % RACKS
rack           # gives 1
board[rack]    # gives "stairs"
```

```task
which-part
```

## Move one rack

To move a rack, bring its coats to the new counter, change the board, and clear the old place. The order of these steps matters: the board must not send guests to an empty rack.

```python
door, balcony = {1: ["blue coat", "raincoat"]}, {}
where = {1: door}

balcony[1] = list(door[1])    # 1. copy
where[1] = balcony            # 2. change the board
del door[1]                   # 3. clear the old place

where[1][1]    # gives ["blue coat", "raincoat"]
```

A machine has three methods for this. `read(part)` gives all orders of a part, `add_all(orders, part)` stores them on another machine, and `drop(part)` deletes them.

```task
move-a-part
```

## Give the new one its fair share

How many parts should move? With 5 machines and 64 parts, each machine should have about 64 / 5, so 12 whole parts. Take them one at a time, always from the machine that has the most.

Python's `max` can use a rule to compare. `list.count` makes a good one:

```python
board = ["door", "stairs", "door", "bar", "door"]

board.count("door")                               # gives 3
max(["door", "stairs", "bar"], key=board.count)   # gives "door"
board.index("door")                               # gives 0
```

`index` gives the first place where something stands, so here it's the first rack at the door.

```task
fair-share
```
