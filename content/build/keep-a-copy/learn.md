In module 1, your code survived a power cut, because every order was on the disk. Tonight the disk itself was gone. We'll start in a restaurant again, and then swap in the real parts.

## Picture the booking book

Asha is the head waiter. Every table booking goes into her book, and nobody else has one.

```scene
one-book
```

Asha did nothing wrong. The restaurant did: it had **one** book, and everything depended on it.

## Now the real parts

Let's give the restaurant's cure to our database. Two more machines keep a copy of every order. One machine takes the orders, and it is called the **leader**. The others are its **followers**.

```scene
three-machines
```

If the leader dies, a follower takes over. This is called a **failover**.

## Isn't a backup enough?

Thali has a backup from every night at 3 am. It's worth having, for example when somebody deletes the wrong table. But it's old when you need it, and it takes time to load.

```bars
how-much-is-missing
```

A follower is a copy that is never finished: every new order is sent to it, all day long. So it's almost up to date, and it's already running.

**Almost** is the word to remember. A copy on another machine is always a little behind, and most of this module is about that little bit.
