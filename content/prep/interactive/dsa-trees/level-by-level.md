Recursion goes down one side to the very bottom before it even looks at the other. For some questions that's the wrong order.

## The idea: a queue

At a counter, whoever comes first is served first. Put the root into the queue. Whenever you serve a node, its children go to the **end**. So all nodes of one level are served before the first one of the next.

## Watch it in a building

A group of 30 people stands at the door and looks for the nearest room that is big enough. The number in each node is the number of seats.

```replay
first-big-room
```

Recursion would have gone down on the left first and found the room with 80 seats. That one fits, too, but it's further away.

## Now with rows

This time you also want to know where one level ends.

```task
rows
```

```task
from-the-right
```
