---
id: shelf-roblox-2021-outage
title: Roblox Return to Service
track: shelf
kind: reading
minutes: 5
summary: A 73-hour outage that started in the service-discovery cluster everything depended on.
sources:
- title: Roblox, Roblox Return to Service 10/28-10/31 2021 (2022)
  url: https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021
lastVerified: '2026-12-14'
read:
  url: https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021
  type: postmortem
  publisher: Roblox
  year: 2022
  minutes: 30
  topics:
  - replication-and-consensus
  - reliability-and-observability
  weeks:
  - 8
---

## Why read it

Many designs draw a small box labelled "service discovery" or "config store" and move on. Roblox's three-day outage shows what happens when that box, a consensus-based cluster, slows down and everything depends on it. It also shows how hard diagnosis is when your monitoring shares the same dependency.

## What to look for

- What Consul did for Roblox, and how many services needed it.
- The two problems that combined to slow the cluster.
- Why diagnosis and the restart took so long.

## Key ideas

- Roblox ran one large Consul cluster for service discovery, health checks and key-value storage; almost every service depended on it.
- Under heavy load, a newly enabled streaming feature caused contention, and a performance problem in the embedded database Consul uses for its Raft log made every write increasingly expensive.
- With Consul slow, services could not find each other, and the monitoring that would have explained why also depended on it.
- Bringing back a system of that size meant restarting carefully and limiting traffic, since a cold start puts its own load spike on every cache and dependency.
- Afterwards they split critical workloads across more clusters and reduced the blast radius of any one of them.

## Use it in an interview

When you add a coordination service (ZooKeeper, etcd, Consul), say how you keep it from being a single point of failure: "keep it small, give critical paths a cached fallback if it is slow, and run separate clusters for separate concerns."
