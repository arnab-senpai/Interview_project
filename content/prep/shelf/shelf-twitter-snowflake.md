---
id: shelf-twitter-snowflake
title: Announcing Snowflake
track: shelf
kind: reading
minutes: 5
summary: Why Twitter built its own 64-bit, roughly time-ordered ID service when it left MySQL.
sources:
- title: Twitter Engineering, Announcing Snowflake (2010)
  url: https://blog.x.com/engineering/en_us/a/2010/announcing-snowflake
lastVerified: '2026-12-14'
read:
  url: https://blog.x.com/engineering/en_us/a/2010/announcing-snowflake
  type: article
  publisher: Twitter Engineering
  year: 2010
  minutes: 5
  topics:
  - sharding-and-hot-keys
  designs:
  - unique-id-generator
  weeks:
  - 6
---

## Why read it

Snowflake is the name interviewers expect to hear in the unique ID design. The original announcement is very short and gives the requirements in Twitter's own words, which helps you explain why the design looks the way it does rather than just reciting it.

## What to look for

- The requirements: rate, availability, ordering and size.
- What the ID is built from.
- Why the simpler options did not fit.

## Key ideas

- Twitter needed tens of thousands of IDs a second, from a highly available system, without central coordination on every ID.
- IDs only had to be roughly sorted: tweets made around the same second get nearby IDs ("k-sorted"), which is enough for timelines.
- IDs had to fit in 64 bits, because changing the size of tweet IDs had been painful before.
- An ID combines a timestamp, a worker number and a sequence number. Worker numbers are assigned at start-up (via ZooKeeper), so workers never talk to each other while generating IDs.
- UUIDs were rejected for being 128 bits; MySQL ticket servers and ZooKeeper sequential nodes for ordering or performance reasons.

## Use it in an interview

Explain "roughly sorted" precisely: "IDs from different workers in the same millisecond are not strictly ordered, and clock skew between workers can reorder them slightly. For a feed that is fine; for a ledger I would not rely on it."
