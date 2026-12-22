Your chain can move any node in a few steps. But it can't **find** one: for that, you'd have to walk along it.

A dict finds everything at once. But it doesn't know what was used last.

## The idea: a list that says where everything is

```replay
name-tags
```

The dict doesn't hold the plate or the photo. It holds **the node itself**, and from there you're right in the middle of the chain.

## Now the cache

```task
get
```

```task
put
```

Here is the whole thing once more in slow motion:

```scene
lru-evict
```
