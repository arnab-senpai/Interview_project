**Thursday.** The rider team wants to save where every rider is: 20,000 riders, every 5 seconds. That's **4,000 writes a second**, all day long. Almost nobody ever reads them again. The only question that comes often is "where is Ravi **now**?"

In a B-tree, each of these writes goes to its own page somewhere on the disk, and again for every index. What if you didn't look for the right place at all?

## Watch a kitchen count its stock

```replay
stock-list
```

Writing is as fast as it can be, because it's always at the end. Finding is slower.

## Now the riders

A storage engine built this way is called an **LSM tree**. It does two things better than the kitchen: it keeps the newest entries **in memory**, and it writes them to the disk in whole **files** that never change again.

Here a `File` stands for a file on the disk. `File(rows)` writes one, and `file.find(key)` opens it and returns the value, or `None`.

```task
put
```

```task
get
```

```task
tidy
```

## The same with all its parts

A real engine also writes each entry to a log first. If the machine dies, the memory is gone, but the log isn't.

```scene
lsm-path
```
