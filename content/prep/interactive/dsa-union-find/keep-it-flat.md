Your union-find gives right answers. But look at this list: `[0, 0, 1, 2, 3]`. 4 points to 3, 3 to 2, 2 to 1, and 1 to 0. With a million accounts in such a line, every `find` takes a million steps.

## The idea: new signs at every house

If you've walked the long way once, make sure that nobody has to do it again.

## Watch the postman

```replay
moved
```

## Now your groups

```task
compress
```

The second change makes sure that there are no long lines in the first place.

```task
by-size
```
