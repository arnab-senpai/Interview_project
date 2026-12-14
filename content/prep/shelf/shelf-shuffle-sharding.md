---
id: shelf-shuffle-sharding
title: Workload isolation using shuffle-sharding
track: shelf
kind: reading
minutes: 5
summary: How giving each customer a random small set of servers stops one bad customer from taking down everyone.
sources:
- title: Colm MacCárthaigh, Workload isolation using shuffle-sharding (Amazon Builders' Library)
  url: https://builder.aws.com/content/3F06NpJ8YeoIGP8VHTw4n81pFn8/workload-isolation-using-shuffle-sharding
lastVerified: '2026-12-14'
read:
  url: https://builder.aws.com/content/3F06NpJ8YeoIGP8VHTw4n81pFn8/workload-isolation-using-shuffle-sharding
  type: article
  publisher: Amazon Builders' Library
  authors: Colm MacCárthaigh
  minutes: 15
  topics:
  - l7-load-balancer
  weeks:
  - 3
---

## Why read it

A load balancer spreads traffic, but it also spreads harm: one customer sending poison requests can knock over every server behind it. This article explains the trick AWS uses to contain that, with simple arithmetic you can repeat in an interview.

## What to look for

- What goes wrong with plain sharding when one shard gets a poison request.
- How the number of possible "shuffle shards" grows with a few servers per customer.
- What the client has to do for the scheme to work.

## Key ideas

- With no isolation, one bad customer can hurt every server, so everyone is affected.
- Plain sharding puts each customer on one shard, so a bad customer only hurts its shard's neighbours. Better, but those neighbours all go down together.
- Shuffle sharding gives each customer a random combination of a few servers out of many. Two customers rarely share the same whole combination, so even when a bad customer takes out all of its servers, almost every other customer still has a healthy one left.
- It needs clients that retry on another server in their set, which is why it pairs with good retry logic.

## Use it in an interview

When the interviewer asks about noisy neighbours or multi-tenant isolation, describe this in one line: "each tenant gets a random handful of workers, so a tenant that crashes its workers overlaps fully with almost nobody." Then add the retry requirement.
