Every night, Thali puts its log files together, two at a time. Which two first? The two smallest. And after that? The two smallest **again**, but now there's a new file among them.

If you sort the list each time, you do far too much work. You don't want to know the whole order. You want to know who's next.

## The idea: a waiting room

In a hospital, nobody makes a full list of all patients by urgency. They only have to know who's the most urgent **now**. And new people keep coming.

## Watch it there

The number is the urgency, and 1 is the most urgent. The heap is drawn as a tree. Look at the top.

```replay
waiting-room
```

In memory, the tree is a plain list. The one at place `i` has its two children at `2i + 1` and `2i + 2`.

## Now the files

`heapify`, `heappush` and `heappop` are already imported.

```task
merge-files
```
