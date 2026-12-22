Every night at 2 a.m., a program pays Thali's riders. For safety it runs on three machines, and only one of them may pay. So each one tries to take a **lock** first: "it's mine for 30 seconds".

On Tuesday, machine A takes the lock and begins to pay. Then it **freezes**, for 40 seconds. That happens: the memory is being cleaned up, or the whole machine is being moved. After 30 seconds the lock is free again. B takes it and goes on paying.

Then A wakes up. For A, no time has passed. It believes that it still has the lock, and pays the same riders again. **212 riders were paid twice.**

"Then A should check again before each payment." It did. It can also freeze **between** the check and the payment.

A can't know. So somebody else has to notice.

## Watch the door of a hotel

```replay
hotel
```

The old guest still has a card, and they may be sure that the room is theirs. It doesn't matter what they believe. **The door decides.**

## Now the payouts

The lock gives out a number with every new owner: 1, 2, 3 and so on. And whoever pays has to show the number.

```task
take-it
```

```task
numbers
```

```task
the-door
```

## Tuesday once more

```scene
lock-pause
```
