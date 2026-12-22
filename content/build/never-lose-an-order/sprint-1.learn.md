We'll fix this in small steps. First you build a simple store that works on a normal day. It won't survive a power cut yet, and that's fine: you'll see exactly how it breaks, so you know what to fix.

## What the store has to do

It has two jobs:

- **When an order comes in:** remember it, save it, tell the customer.
- **When the program starts:** read the file, so it knows about the orders from before.

Step through both jobs here. Watch the program's memory go empty at the restart, and fill up again from the file.

```scene
restart
```

## How a dictionary gets into a file

A file holds text, and your orders are a Python dictionary. JSON turns one into the other.

```python
import json

json.dumps({"o1": 431})      # gives '{"o1": 431}'
json.loads('{"o1": 431}')    # gives {"o1": 431}
```

`dumps` makes text to save. `loads` turns the text back into a dictionary.

## The same thing, already solved

Here is a smaller store that does the same two jobs. It remembers which dishes are sold out. Read it line by line. Yours will have the same shape.

```python
class SoldOut:
    def __init__(self, disk):
        self.disk = disk
        text = disk.read()                       # "" the very first time
        self.dishes = json.loads(text or "{}")   # no text? start empty

    def mark(self, dish, portions_missed):
        self.dishes[dish] = portions_missed      # 1. remember it
        self.disk.write(json.dumps(self.dishes)) # 2. save everything
```

- `text or "{}"` handles the first start. There is no file yet, and `json.loads("")` would be an error.
- `write` replaces the whole file, so it always gets the whole dictionary.

Your order store needs one more line that this one doesn't have: telling the customer.
