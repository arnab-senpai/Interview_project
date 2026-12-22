In CityPark's control room, somebody blocks the wrong parking spot. "Give us an undo button", they say.

But undo **what**? A method call is over when it's over. Nobody can look back at it later. So the program would have to remember what was done, and have an `if` for each kind of action.

## The idea: a note on the fridge

"Set the heating to 23." A note like that is an **action you can hold in your hand**. You can leave it there and carry it out later. And if you write down what it was before, you can also take it back.

## Watch a note at work

```replay
fridge-note
```

## Now the control room

A `Spot` has a `name` and a `status`: `"free"`, `"blocked"` or `"reserved"`.

```task
block
```

```task
console
```

If you want to see it once more, here is CityPark's own console:

```scene
command-undo
```
