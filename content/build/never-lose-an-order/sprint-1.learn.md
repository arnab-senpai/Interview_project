We'll fix this in small steps. First you build a simple store that works on a normal day. It won't survive a power cut yet, and that's fine: you'll see exactly how it breaks, so you know what to fix.

Your own store, `OrderStore`, is already started in the editor. Leave it as it is until you reach the first **Your turn** card.

## What the store has to do

It has two jobs:

- **When an order comes in:** remember it, save it, tell the customer.
- **When the program starts:** read the file, so it knows about the orders from before.

## Watch a smaller store do it

This one remembers which dishes are sold out. It does the same two jobs, and the line that is running lights up in its code. Read it here, then you'll write the same idea in your own store.

```scene
sold-out
```

A file holds text, and `self.dishes` is a Python dictionary. JSON turns one into the other: `dumps` makes the text to save, and `loads` turns it back.

```python
json.dumps({"dosa": 3})      # gives '{"dosa": 3}'
json.loads('{"dosa": 3}')    # gives {"dosa": 3}
```

## Now your store: a new order

Now go to the editor. `OrderStore` has the same shape, with orders instead of dishes, and one extra line that tells the customer.

```task
save-and-tell
```

## Then the start

`text or "{}"` in the picture handles the very first start. There is no file yet, and `json.loads("")` would be an error.

```task
read-at-start
```
