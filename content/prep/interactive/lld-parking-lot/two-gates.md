**"And now two cars come at the same moment, at two gates."**

There is one free spot. Look closely at what happens.

```scene
parking-race
```

The mistake sits **between** two lines. "Is it free?" and "take it" are two steps, and the other gate can slip in between. It's rare, and no normal test finds it.

## The idea: one key

A petrol station has one key for its toilet. Nobody has to check whether someone is inside. If the key isn't on its hook, you wait.

A **lock** is that key. In Python, `with self.lock:` takes the key, and gives it back at the end of the block, even after an error.

```task
lock-it
```

```task
not-too-much
```
