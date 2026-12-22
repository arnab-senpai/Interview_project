Without a cache, the reads were the problem. But the likes would have stopped everything all the same. 20,000 people a second want to change **one** row, and only one can do it at a time.

Does each like really have to be in the database at once? Nobody notices if the heart says 48,213 or 48,713. So the likes can wait for a moment, and travel **together**.

## Watch a letter box

```replay
post-office
```

## Now the likes

Each server has a `Basket`. `self.save(batch)` writes a dictionary such as `{"dosa": 500, "idli": 3}` to the database, in one go. `now` is the time in seconds.

```task
basket
```

```task
clock
```

```task
failed
```
