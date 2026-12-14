---
id: shelf-bigtable
title: 'Bigtable: A Distributed Storage System for Structured Data'
track: shelf
kind: reading
minutes: 5
summary: The paper that put memtables, SSTables and compaction into every storage engine since.
sources:
- title: 'Chang et al., Bigtable: A Distributed Storage System for Structured Data (OSDI 2006)'
  url: https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/
lastVerified: '2026-12-14'
read:
  url: https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/
  type: paper
  publisher: USENIX OSDI
  authors: Fay Chang, Jeffrey Dean et al.
  year: 2006
  minutes: 60
  topics:
  - btrees-vs-lsm-trees
  weeks:
  - 5
---

## Why read it

The storage-engines chapter explains LSM trees in the abstract. Bigtable is where most engineers first met them in a real system: writes go to a log and an in-memory table, which is flushed to immutable sorted files and compacted in the background. HBase and Cassandra's storage both descend from it.

## What to look for

- The data model: rows, column families, timestamps, and why rows are kept sorted.
- The write path (commit log, memtable, SSTable) and the read path (memtable plus several SSTables).
- What Bloom filters and compactions are for.

## Key ideas

- A table is a sorted map from (row, column, timestamp) to a value. Rows are kept in order and split into ranges called tablets, each served by one tablet server.
- A write is appended to a commit log for durability and inserted into an in-memory memtable. When the memtable fills, it is written out as an immutable sorted file (an SSTable).
- A read may have to merge the memtable with several SSTables. Background compactions merge SSTables to keep that number small.
- Bloom filters let a read skip SSTables that certainly do not hold the row, which saves disk reads.
- Sorted rows make range scans cheap, so choosing the row key decides what queries are fast.

## Use it in an interview

When you pick a store for a write-heavy workload, explain why an LSM design suits it: "writes are sequential appends and a memtable insert, so they are cheap; the price is reads that check several files and background compaction." Bigtable is the reference to cite.
