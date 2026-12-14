---
id: shelf-kleppmann-distributed-locking
title: How to do distributed locking
track: shelf
kind: reading
minutes: 5
summary: Why a lock with a timeout is not enough for correctness, and how fencing tokens fix it.
sources:
- title: Martin Kleppmann, How to do distributed locking (2016)
  url: https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html
lastVerified: '2026-12-14'
read:
  url: https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html
  type: article
  publisher: Martin Kleppmann's blog
  authors: Martin Kleppmann
  year: 2016
  minutes: 25
  topics:
  - distributed-locking-fencing
  designs:
  - ticket-booking
  weeks:
  - 10
---

## Why read it

The locking chapter introduces fencing tokens. This is the article that made them famous, written as a critique of a popular Redis locking algorithm. Its diagrams of a paused client writing after its lock expired are the clearest explanation of the problem anywhere.

## What to look for

- The two reasons to take a lock: efficiency or correctness.
- The scenario where a client's lock expires while it is paused.
- What a fencing token is and who checks it.

## Key ideas

- If a lock only avoids doing the same work twice (efficiency), an occasional failure is acceptable and a simple lock is enough. If two holders would corrupt data (correctness), you need more.
- A lock with an expiry can run out while its holder is paused (garbage collection, a slow network, a stopped process). Another client takes the lock, and the first one wakes up and writes anyway.
- The fix: the lock service hands out a number that increases with every grant (a fencing token). The storage service rejects any write with a token lower than one it has already seen.
- Algorithms that depend on clocks and timing assumptions cannot guarantee safety when those assumptions break. For correctness, use a consensus-based lock service and fencing.

## Use it in an interview

In ticket booking or any "only one may" design, say what protects the data if the lock fails: "the lock gives a fencing token; the seat table only accepts a write with a token at least as high as the last one, so a stale holder cannot double-book." Or avoid the lock with a conditional write.
