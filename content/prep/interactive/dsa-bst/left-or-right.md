The Thali app has a filter: "delivery up to ₹40". For that, it needs the restaurants by their delivery fee, and new ones are added all the time.

A sorted list finds things quickly, but a new restaurant in the middle moves all the others along. A dict is quick, but has no order at all.

## The idea: a shoe shop with signs

In this shop, each shelf has a sign: "Smaller sizes to the left, larger ones to the right." You don't need to know the shop. You read the sign and go.

A tree with this rule is a **binary search tree**. The rule holds for everything below a node, not only for the next one.

## Watch it in the shop

Which is the smallest shoe?

```replay
smallest-shoe
```

Three of the eight shelves were enough.

## Now the fees

`Node` is ready, with `val`, `left` and `right`.

```task
find
```

```task
insert
```
