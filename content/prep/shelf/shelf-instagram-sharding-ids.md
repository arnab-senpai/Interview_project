---
id: shelf-instagram-sharding-ids
title: Sharding & IDs at Instagram
track: shelf
kind: reading
minutes: 5
summary: Thousands of logical shards on a few Postgres servers, and 64-bit IDs made inside the database.
sources:
- title: Instagram Engineering, Sharding & IDs at Instagram
  url: https://instagram-engineering.com/1cf5a71e5a5c
lastVerified: '2026-12-14'
read:
  url: https://instagram-engineering.com/1cf5a71e5a5c
  type: article
  publisher: Instagram Engineering
  minutes: 10
  topics:
  - sharding-and-hot-keys
  designs:
  - unique-id-generator
  weeks:
  - 6
---

## Why read it

Two interview topics in one short post. It shows the "many logical shards, few physical servers" trick that makes resharding painless, and a 64-bit, time-sortable ID scheme that needs no extra service. It is the most common reference for the unique ID design.

## What to look for

- Their requirements for an ID, and the alternatives they rejected.
- The bit layout of the ID.
- How logical shards map to physical servers, and why that helps later.

## Key ideas

- They wanted IDs that sort by time, fit in 64 bits, and add as few new moving parts as possible.
- Each ID is 41 bits of milliseconds since a custom epoch, 13 bits of logical shard id, and 10 bits of a per-shard sequence, so each shard can make 1,024 IDs per millisecond.
- The ID is generated inside Postgres by a stored function used as the column default, so there is no separate ID service to run.
- Data lives in several thousand logical shards (Postgres schemas) spread over far fewer physical servers. Moving a logical shard to a new server is a copy, not a re-hash of all the data.
- They rejected UUIDs (128 bits, not time-ordered), a separate Snowflake-style service (more infrastructure) and ticket databases (a single point of failure or lost ordering).

## Use it in an interview

In the unique ID design, draw the bit layout and say what each part buys: "time first so IDs sort and index well, shard id so no coordination is needed, sequence for many IDs per millisecond." Then mention logical shards when the interviewer asks about growth.
