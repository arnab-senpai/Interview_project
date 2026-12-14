---
id: shelf-memcache-facebook
title: Scaling Memcache at Facebook
track: shelf
kind: reading
minutes: 5
summary: The paper behind look-aside caching at scale, including the lease trick that stops a cache stampede.
sources:
- title: Nishtala et al., Scaling Memcache at Facebook (NSDI 2013)
  url: https://www.usenix.org/system/files/conference/nsdi13/nsdi13-final170_update.pdf
lastVerified: '2026-12-14'
read:
  url: https://www.usenix.org/system/files/conference/nsdi13/nsdi13-final170_update.pdf
  type: paper
  publisher: USENIX NSDI
  authors: Rajesh Nishtala et al.
  year: 2013
  minutes: 60
  topics:
  - caching-and-stampede
  weeks:
  - 4
---

## Why read it

The caching chapter's stampede problem is solved in this paper with leases. It is the most cited real description of a look-aside cache serving billions of reads a second, and the first half (one cluster) is readable in under an hour.

## What to look for

- How a read and a write flow through cache and database (look-aside, delete on write).
- The two problems leases solve: stale sets and thundering herds.
- Why they delete keys on write instead of updating them.

## Key ideas

- Look-aside caching: the web server reads the cache, on a miss reads the database, then fills the cache. On a write it updates the database and deletes the cache key.
- Deleting rather than updating is idempotent and safe to repeat; an update could race and leave an older value behind.
- A lease is a token the cache hands to one client on a miss. Only the holder may fill the key, which stops a slow, stale fill from overwriting a newer value.
- The cache hands out a token for a hot key only every few seconds; other clients that miss in the meantime wait briefly and retry, so a popular key that expires sends one request to the database, not thousands.
- Later sections cover replication across clusters and regions; skim them the first time.

## Use it in an interview

When the interviewer asks what happens when a hot key expires, name the fix: "only one request refills it, using a lease or a lock; the others wait a few milliseconds or get a slightly stale value." Citing Facebook's leases shows you know it works at scale.
