---
id: shelf-facebook-tao
title: 'TAO: Facebook''s Distributed Data Store for the Social Graph'
track: shelf
kind: reading
minutes: 5
summary: A graph-aware read-through cache in front of sharded MySQL, built for a feed's read-heavy load.
sources:
- title: 'Bronson et al., TAO: Facebook''s Distributed Data Store for the Social Graph (USENIX ATC 2013)'
  url: https://www.usenix.org/conference/atc13/technical-sessions/presentation/bronson
lastVerified: '2026-12-14'
read:
  url: https://www.usenix.org/conference/atc13/technical-sessions/presentation/bronson
  type: paper
  publisher: USENIX ATC
  authors: Nathan Bronson et al.
  year: 2013
  minutes: 60
  topics:
  - caching-and-stampede
  - sharding-and-hot-keys
  designs:
  - news-feed
  weeks:
  - 7
---

## Why read it

A news feed reads the social graph constantly: friends, likes, comments. TAO is how Facebook served those reads, and it shows a different answer from the look-aside cache of the memcache paper. It is a good model for any read-heavy design with relationships.

## What to look for

- The data model: objects and associations.
- How the cache tiers are arranged (leaders and followers) and who talks to the database.
- What consistency TAO promises, and what it does not.

## Key ideas

- Everything is an object (a user, a post) or an association between two objects (likes, friend of), each with a type and a time. Queries are simple: get an object, list a node's associations of a type, newest first.
- Data is sharded in MySQL; TAO is a cache in front of it that understands these queries, so it can cache association lists, not just single keys.
- Caches are in two tiers. Many follower caches serve reads; a leader cache per shard talks to the database and keeps followers up to date. This keeps the database load and the number of writers per shard small.
- Writes go through the leader to the primary region's database. Remote regions read locally and see writes after replication, so TAO is eventually consistent across regions, with care taken that a user sees their own writes.

## Use it in an interview

In a news feed, say how you serve the graph reads: "a read-through cache that knows association lists, in front of sharded storage, with a leader per shard so the database sees few writers." Mentioning that the cache tier is the main read path, not an add-on, shows scale awareness.
