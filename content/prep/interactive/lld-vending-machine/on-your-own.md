A food order goes through these stages:

`placed`, then `cooking`, then `on the way`, then `delivered`

Write a class `Order(price)` with:

- `status`: the name of the stage, exactly as above, or `"cancelled"`
- `next()`: goes to the next stage. After `delivered` it's a `ValueError`
- `cancel()`: cancels the order and returns the refund:
  - while it's `placed`: the full price
  - while it's `cooking`: half of it, `price // 2`
  - after that: a `ValueError`, and nothing changes

A cancelled order can't go on and can't be cancelled again. Both are a `ValueError`.

`Order` itself should have no `if` about its stage.
