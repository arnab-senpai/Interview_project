---
id: shelf-cap-twelve-years-later
title: 'CAP Twelve Years Later: How the "Rules" Have Changed'
track: shelf
kind: reading
minutes: 5
summary: The author of CAP explains what it really says, and why 'pick two of three' misleads.
sources:
- title: 'Eric Brewer, CAP Twelve Years Later: How the Rules Have Changed (InfoQ / IEEE Computer, 2012)'
  url: https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/
lastVerified: '2026-12-14'
read:
  url: https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/
  type: article
  publisher: InfoQ (reprinted from IEEE Computer)
  authors: Eric Brewer
  year: 2012
  minutes: 30
  topics:
  - cap-and-pacelc
  weeks:
  - 6
---

## Why read it

The CAP chapter warns that "we pick AP" is a weak answer. Here Brewer himself explains why: partitions are rare, the choice only applies while one is happening, and a good system plans how to detect a partition, keep working in a limited way, and repair afterwards.

## What to look for

- Why "two of three" is misleading.
- The three steps of handling a partition.
- How systems recover after a partition heals.

## Key ideas

- You cannot opt out of partitions in a distributed system, so the real choice is what to give up while one is happening: some availability or some consistency.
- That choice can be made per operation and per piece of data, not once for the whole system.
- Handling a partition has three steps: notice it, run in a partition mode that limits risky operations, and recover when it heals.
- Recovery means merging the two sides' histories and compensating for mistakes, for example by reversing an operation or apologising to a customer. Commutative operations and conflict-free data types make merging easier.

## Use it in an interview

Replace "it's AP" with a sentence per feature: "while the regions are cut off, we keep accepting likes and merge counts later, but we stop accepting payments in the minority region." That is exactly the per-operation choice Brewer describes.
