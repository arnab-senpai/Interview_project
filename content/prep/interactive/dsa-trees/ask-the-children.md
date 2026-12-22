Thali plans its riders by area. It cuts a city into two halves, each half into two smaller areas, and so on, until an area is small enough for one hub.

That's a **tree**. Each area has a left and a right one below it, or nothing.

The operations team asks: "How many orders are waiting in the whole city?"

## The idea: trust the people below you

You're the head of a large office, and you want to know how many people work there. You don't walk through every room. You ask your two deputies. They ask **their** two. Each one adds up two numbers and says the result.

Nobody has to understand the whole office. In code, "asking" is calling the same function again. That's **recursion**.

## Watch it on a family

Who's the oldest? Look at which nodes are waiting, and when the answers come back up.

```replay
oldest
```

## Now the city

`Node` is ready. It works like `TreeNode` on LeetCode: `area.val` is the number of orders waiting in this area, and `area.left` and `area.right` are the areas below, or `None`.

```task
total
```

```task
levels
```
