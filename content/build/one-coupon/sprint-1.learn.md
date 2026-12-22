We start with the simpler half of the problem. In the evening run, 38 coupons were used twice. But 18 more were **gone**, and nobody had used them.

## A half-finished order

```scene
wiped-too-early
```

The order was stopped in the middle, and the first half stayed. That's what happened to our 18 coupons: the coupon was marked, and then the restaurant said that it was closed.

You could try to undo it. But what if somebody has already looked at the board in the meantime? It's easier not to show anything until you're sure.

## Write it on a notepad first

Each customer gets a `Tx`, short for transaction. Its `writes` are the notepad: a dictionary with everything that this customer wants to change.

```python
board = {"chocolate": "free", "lemon": "free"}
tara = Tx()

tara.writes["chocolate"] = "for Mrs Rao"
board["chocolate"]    # gives "free"
tara.writes           # gives {"chocolate": "for Mrs Rao"}
```

Tara's note exists, and nobody else can see it. If Mrs Rao hangs up, Tara tears off the page. Nothing has to be undone, because nothing has happened yet.

```task
notepad
```

## See your own notes

There's a small catch. If Tara looks at the board again during the same call, it still says "free", although she has just promised that cake to Mrs Rao. So look at the notepad first, and then at the board.

```python
board = {"chocolate": "free", "lemon": "free"}
notes = {"chocolate": "for Mrs Rao"}

def look(cake):
    if cake in notes:
        return notes[cake]
    return board.get(cake)

look("chocolate")    # gives "for Mrs Rao"
look("lemon")        # gives "free"
```

```task
own-notes
```

## Then everything at once

When the call is over and everything is clear, Tara copies her whole page to the board in one go. This moment is called the **commit**. Before it, others see none of her changes. After it, they see all of them.

```python
board = {"chocolate": "free", "lemon": "free"}
notes = {"chocolate": "for Mrs Rao", "order 7": "chocolate, 5 pm"}
board.update(notes)
board["chocolate"], len(board)    # gives ("for Mrs Rao", 3)
```

And if the power fails in the middle of this copying? Then you need the log from module 1: write the whole page to the log first, and then to the board. Here we leave that out, to look at one problem at a time.

```task
all-at-once
```
