---
id: shelf-raft
title: In Search of an Understandable Consensus Algorithm (Raft)
track: shelf
kind: reading
minutes: 5
summary: 'The consensus algorithm written to be understood: one leader, terms, and a log replicated to a majority.'
sources:
- title: Diego Ongaro and John Ousterhout, In Search of an Understandable Consensus Algorithm, extended version (USENIX ATC 2014)
  url: https://raft.github.io/raft.pdf
lastVerified: '2026-12-14'
read:
  url: https://raft.github.io/raft.pdf
  type: paper
  publisher: USENIX ATC
  authors: Diego Ongaro, John Ousterhout
  year: 2014
  minutes: 75
  topics:
  - replication-and-consensus
  weeks:
  - 5
---

## Why read it

Leader election and failover come up in every replication discussion, and Raft is how most modern systems (etcd, Consul, CockroachDB) do it. The paper was written to be readable, and sections 5.1 to 5.4 are enough to answer any interview question on consensus.

## What to look for

- How a leader is elected, and what a term is for.
- When an entry counts as committed.
- The rule that stops a stale node from becoming leader.

## Key ideas

- Servers are followers, candidates or the leader. Time is split into numbered terms, each with at most one leader.
- A follower that hears nothing from a leader for a randomised timeout becomes a candidate and asks for votes. A majority of votes makes it leader for that term. The random timeouts make split votes rare.
- The leader appends client commands to its log and replicates them. An entry is committed once a majority has stored it, and only then is it applied.
- A node only votes for a candidate whose log is at least as up to date as its own, so a new leader always has every committed entry.
- Because everything needs a majority, a five-node cluster keeps working with two nodes down, and a minority side of a partition cannot make progress.

## Use it in an interview

When you need one leader (for a lock service, a metadata store or a primary database), say "a Raft group of three or five nodes, majority commit, so we survive one or two failures and a partitioned minority stops accepting writes." That is precise and correct.
