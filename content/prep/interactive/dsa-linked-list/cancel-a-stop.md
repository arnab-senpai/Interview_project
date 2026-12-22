A Thali rider in Bengaluru has a bag full of orders. The app keeps the route as a **chain**: each stop knows only the stop that comes after it.

That's a **linked list**. In a Python list, every item has a number, and you can jump to number 7. In a chain, you have the first stop, and you follow the arrows.

Why would anyone want that? Because one change is one arrow. In a Python list, everything behind the change has to move along.

## Watch it on a train

A new wagon goes into the middle of a train. Watch the arrows, and the order in which they change.

```replay
new-wagon
```

## Now the route

A customer cancels. Their stop has to leave the chain.

`Node` is ready. It works like `ListNode` on LeetCode: `node.val` is the order, and `node.next` is the next stop, or `None` at the end.

```task
point-past
```

```task
the-first-too
```
