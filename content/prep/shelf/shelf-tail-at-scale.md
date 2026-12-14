---
id: shelf-tail-at-scale
title: The Tail at Scale
track: shelf
kind: reading
minutes: 5
summary: Why rare slow responses dominate at scale, and the hedged-request tricks Google uses to hide them.
sources:
- title: Jeffrey Dean and Luiz André Barroso, The Tail at Scale (Communications of the ACM, 2013)
  url: https://research.google/pubs/the-tail-at-scale/
lastVerified: '2026-12-14'
read:
  url: https://research.google/pubs/the-tail-at-scale/
  type: paper
  publisher: Communications of the ACM
  authors: Jeffrey Dean, Luiz André Barroso
  year: 2013
  minutes: 40
  topics:
  - reliability-and-observability
  - l7-load-balancer
  weeks:
  - 8
---

## Why read it

The reliability chapter talks about percentiles. This paper explains why p99 matters so much more than the average once one user request fans out to many servers, and it gives practical techniques that interviewers love to hear: hedged requests and tied requests.

## What to look for

- The arithmetic of fan-out: why one slow server in a hundred makes most requests slow.
- Where variability comes from on a shared machine.
- Hedged and tied requests, and what they cost.

## Key ideas

- If a request waits on 100 servers and each is slow 1% of the time, most requests will hit at least one slow server. At scale, the tail of each component becomes the typical case of the whole.
- Latency varies for many reasons that cannot all be removed: shared resources, background jobs, garbage collection, queueing.
- Hedged requests: send the request to one replica, and if it has not answered within about the 95th percentile time, send it to another and use whichever answers first. This adds only a few percent of extra load.
- Tied requests: send to two replicas at once, each knowing about the other, and cancel the second when the first starts work.
- The goal is a tail-tolerant system, built to give fast answers from components that are sometimes slow.

## Use it in an interview

When your design fans out (search across shards, a feed built from many sources), say "the p99 of the whole request is driven by the slowest shard, so I would hedge requests after the p95 time and set a deadline that returns partial results."
