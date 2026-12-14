---
id: shelf-dynamo
title: 'Dynamo: Amazon''s Highly Available Key-value Store'
track: shelf
kind: reading
minutes: 5
summary: 'The paper that the key-value store design question is built on: consistent hashing, quorums and always-writable.'
sources:
- title: 'DeCandia et al., Dynamo: Amazon''s Highly Available Key-value Store (SOSP 2007)'
  url: https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf
lastVerified: '2026-12-14'
read:
  url: https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf
  type: paper
  publisher: ACM SOSP
  authors: Giuseppe DeCandia et al.
  year: 2007
  minutes: 75
  topics:
  - consistent-hashing
  - replication-and-consensus
  designs:
  - key-value-store
  weeks:
  - 7
---

## Why read it

The key-value store timed design in week 7 is, almost line by line, a summary of this paper. It is the original source for consistent hashing with virtual nodes, sloppy quorums, hinted handoff and read repair. Section 4 is the part to read closely.

## What to look for

- The table in section 4 that pairs each problem with its technique.
- How keys are placed on the ring and why there are virtual nodes.
- What N, R and W mean, and what happens when a replica is down.

## Key ideas

- Dynamo was built for a shopping cart that must always accept writes, so it chooses availability and resolves conflicts later.
- Keys are placed on a consistent-hash ring; each physical node owns many virtual nodes, which spreads load and moves only a small share of keys when nodes join or leave.
- Each key is stored on N nodes. A write succeeds after W acknowledgements and a read after R replies; choosing R + W > N makes a read overlap the latest write in normal operation.
- If a replica is down, another node takes the write with a hint and hands it back later (hinted handoff). Replicas that drift apart are repaired using Merkle trees.
- Concurrent versions are tracked with vector clocks, and the application may have to merge them, as in a cart that keeps both sets of items.

## Use it in an interview

In the key-value design, use the paper's vocabulary: "consistent hashing with virtual nodes, N = 3, tunable R and W, hinted handoff for temporary failures, Merkle-tree anti-entropy for permanent drift." Then say which conflicts the application must resolve.
