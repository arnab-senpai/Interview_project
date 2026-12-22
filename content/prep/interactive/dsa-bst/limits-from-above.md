Somebody has imported restaurants with a script, and now the filter misses some of them. You suspect that the tree is out of order. How do you check it?

## Watch it on the road

First, a different problem. A lorry starts at the top and may choose at each fork. At each stretch of road there's a bridge, and the number is its height. How tall may the lorry be, so that it gets to the end of **some** road?

```replay
tall-lorry
```

The bridge at the very start still counts at the end. So its height was handed **down** from call to call.

## Now the tree of fees

If you go left at the 30, then everything you'll ever see from there has to be less than 30, however deep you go. If you then go right at the 20, it also has to be more than 20.

So each node has **two** limits, one from each side.

```task
is-sorted-right
```
