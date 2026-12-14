---
id: shelf-discord-trillions-messages
title: How Discord Stores Trillions of Messages
track: shelf
kind: reading
minutes: 5
summary: Hot partitions in a chat store, request coalescing in front of the database, and a move to ScyllaDB.
sources:
- title: Bo Ingram, How Discord Stores Trillions of Messages (Discord blog, 2023)
  url: https://discord.com/blog/how-discord-stores-trillions-of-messages
lastVerified: '2026-12-14'
read:
  url: https://discord.com/blog/how-discord-stores-trillions-of-messages
  type: article
  publisher: Discord
  authors: Bo Ingram
  year: 2023
  minutes: 20
  topics:
  - sharding-and-hot-keys
  designs:
  - chat
  weeks:
  - 6
  - 8
---

## Why read it

The sharding chapter's "hot key" problem, at real scale. A busy channel's partition overloaded its database nodes and slowed everyone sharing them. Discord's fix was not only a new database: a thin service layer that merges identical requests did as much of the work.

## What to look for

- The partition key for messages, and why it creates hot partitions.
- What the data services in front of the database do.
- The before-and-after numbers.

## Key ideas

- Messages are partitioned by channel and a fixed time bucket, so a channel's recent messages sit together and are replicated to three nodes.
- When a huge server announces something, many people read the same partition at once. That partition's nodes slow down, and because queries need a quorum, the slowness spreads to unrelated requests.
- They added data services, written in Rust, between the API and the database. If many requests ask for the same row at the same time, the service sends one database query and shares the answer (request coalescing).
- Requests are routed to these services by channel id with consistent hashing, so requests for one channel meet in the same place and coalesce well.
- They migrated from Cassandra to ScyllaDB; the cluster shrank from 177 nodes to 72 and tail latencies for reads and writes dropped sharply.

## Use it in an interview

When a design has celebrity users or viral items, say how you would stop the hot key from hurting others: "coalesce identical reads in a service layer routed by key, and cache the hottest partitions." Discord is a strong example to name.
