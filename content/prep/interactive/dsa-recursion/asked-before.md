In the queue, each one asked **one** other. But what if each one has to ask **two**? Then two become four, four become eight, and soon the whole city is on the telephone.

That's no trouble if all the questions are **different**. Very often, they aren't. Here's what happens with a staircase of 5 steps:

```text
ways(5)
├── ways(4)
│   ├── ways(3)
│   │   ├── ways(2)
│   │   └── ways(1)
│   └── ways(2)      <- again
└── ways(3)          <- again, with everything below it
    ├── ways(2)      <- again
    └── ways(1)
```

## The idea: a note on the fridge

"What time is dinner?" Six children ask it, one after the other. The first time, you look it up. Then you put a **note on the fridge**, and everybody after that only looks there.

So before each question comes a look at the fridge, and after each answer comes a note.

```task
ways
```

```task
remember
```

Watch in the replay how the notes fill up. In which order?
