You split by customer now. So for each customer you need a rule: which database?

The first idea is always `number % 4` for four databases. It's even, and it's one line.

## Watch what happens with a fifth

```replay
lockers
```

## The idea: many small boxes

If you move house, you don't carry every spoon on its own. You put things into **boxes**, once, and then you carry boxes.

- Each customer belongs to one of 12 **slots**. That never changes. (Thali has 1,024 of them. For the picture, 12 is enough.)
- A short list says which database has which slot.
- A new database gets a few whole slots. Only the list changes.

`owners` is that list: `owners[3]` is the name of the database that has slot 3.

```task
look-up
```

```task
ninth
```

```task
order-number
```
