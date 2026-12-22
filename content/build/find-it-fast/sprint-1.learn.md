We'll do what the restaurant did: keep a second copy of the orders, sorted by customer. A sorted copy that exists only to find things is called an **index**.

Your own code, `OrderHistory`, is already started in the editor. Leave it as it is until you reach the first **Your turn** card.

## Keep a sorted copy

An order is a row: `("Meera", 2, 340)` is customer, order number, amount. Python compares rows from left to right, so sorting them puts all of Meera's orders next to each other, oldest first.

```python
sorted([("Ravi", 1, 90), ("Meera", 6, 210), ("Meera", 2, 340)])    # gives [("Meera", 2, 340), ("Meera", 6, 210), ("Ravi", 1, 90)]
```

`self.files.insert(name, row)` puts a row in its sorted place. To make room, the rows after it move up.

```scene
make-room
```

```task
sorted-copy
```

## Find the page by halving

Now you can look the way people look in a dictionary. Open it in the middle. If the word comes later, forget the first half. Then do the same with what's left.

This example looks for a dish in a cookbook, in a list of pages:

```scene
halving
```

Each look halves what's left, so 1,000 pages need about 10 looks and a million need about 20:

```python
import math
math.ceil(math.log2(1000))       # gives 10
math.ceil(math.log2(1000000))    # gives 20
```

This is called **binary search**. In the cookbook, `pages[middle]` is already in memory. In your code, you fetch it with `self.files.read(name, middle)`.

```task
right-page
```

## Then read on until you're past them

A customer's orders sit next to each other, but they can run over into the next page. So start at the right page and keep reading. Stop when a page ends with someone who comes later in the alphabet.

```task
read-on
```
