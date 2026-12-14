---
id: shelf-abadi-pacelc
title: Consistency Tradeoffs in Modern Distributed Database System Design
track: shelf
kind: reading
minutes: 5
summary: 'The paper that named PACELC: even with no partition, you trade latency for consistency.'
sources:
- title: Daniel J. Abadi, Consistency Tradeoffs in Modern Distributed Database System Design (IEEE Computer, 2012)
  url: https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf
lastVerified: '2026-12-14'
read:
  url: https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf
  type: paper
  publisher: IEEE Computer
  authors: Daniel J. Abadi
  year: 2012
  minutes: 30
  topics:
  - cap-and-pacelc
  weeks:
  - 6
---

## Why read it

CAP only talks about what happens during a partition. Abadi points out that the trade-off you face every single day is different: replicating synchronously costs latency, replicating asynchronously costs consistency. PACELC gives that a name, and it is short and readable.

## What to look for

- Why the latency trade-off exists even when nothing is broken.
- How Abadi classifies systems like Dynamo, Cassandra and PNUTS.
- The three ways to replicate an update, and what each costs.

## Key ideas

- PACELC: if there is a Partition, choose Availability or Consistency; Else, choose Latency or Consistency.
- Any system that replicates data for availability has to decide how to apply updates to replicas. Waiting for remote replicas before replying adds latency; replying first risks a reader seeing old data.
- Systems tuned for low latency in normal operation (Dynamo-style stores) usually also pick availability during partitions: PA/EL. Fully consistent systems are PC/EC.
- The normal-case latency trade-off matters more in practice, because partitions are rare and latency is paid on every request.

## Use it in an interview

After you mention CAP, add the everyday half: "and when nothing is broken, synchronous replication to another region adds about a cross-region round trip to every write, so for this feature I would replicate asynchronously and accept a short stale window."
