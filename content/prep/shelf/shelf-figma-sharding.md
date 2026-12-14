---
id: shelf-figma-sharding
title: How Figma's databases team lived to tell the scale
track: shelf
kind: reading
minutes: 5
summary: 'Horizontally sharding Postgres without a rewrite: colos, a query-routing proxy, and logical before physical.'
sources:
- title: Sammy Steele, How Figma's databases team lived to tell the scale (Figma blog, 2024)
  url: https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/
lastVerified: '2026-12-14'
read:
  url: https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/
  type: article
  publisher: Figma
  authors: Sammy Steele
  year: 2024
  minutes: 20
  topics:
  - sharding-and-hot-keys
  weeks:
  - 6
---

## Why read it

Most sharding articles describe the end state. This one describes the migration: how a team that had already split tables across databases sharded single tables on Postgres while the product kept running. The idea of sharding "logically" first, before moving any data, is worth stealing.

## What to look for

- Vertical partitioning versus horizontal sharding, and when the first stops being enough.
- What a "colo" is, and how it keeps joins and transactions working.
- The difference between logical and physical sharding in their rollout.

## Key ideas

- They first split groups of related tables into separate databases (vertical partitioning). That bought time, but the biggest tables still outgrew one machine.
- Tables that share a shard key (such as a file id or an organisation id) form a colo and live together, so joins and transactions within one key keep working.
- A proxy service parses each query and routes it to the right shard, falling back to a scatter-gather across shards when a query has no shard key.
- They route on a hash of the shard key, which spreads data evenly but makes range scans by key more expensive.
- Logical sharding came first: the application behaved as if tables were sharded while the data still sat on one server, which could be rolled back with a config change. Only then did they split the data physically.

## Use it in an interview

When asked how you would shard an existing database, describe the order: "pick the key from the access pattern, group tables that share it, route through a proxy, run sharded logic on unsharded data first, then move the data." It shows you think about the migration, not only the diagram.
