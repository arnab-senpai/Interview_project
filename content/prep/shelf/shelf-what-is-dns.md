---
id: shelf-what-is-dns
title: What is DNS?
track: shelf
kind: reading
minutes: 5
summary: A clear walk through one DNS lookup, from the browser cache to the authoritative server.
sources:
- title: Cloudflare Learning Center, What is DNS?
  url: https://www.cloudflare.com/learning/dns/what-is-dns/
lastVerified: '2026-12-14'
read:
  url: https://www.cloudflare.com/learning/dns/what-is-dns/
  type: reference
  publisher: Cloudflare Learning Center
  minutes: 15
  topics:
  - dns-and-cdn
  weeks:
  - 2
---

## Why read it

The DNS and CDN chapter tells you where DNS sits in a request. This page slows down and walks through every hop of one lookup, with the names of each kind of server. It is the cleanest free explanation of the parts that interviewers ask about: recursive resolvers, root and TLD servers, and caching with TTLs.

## What to look for

- The four kinds of server a lookup can touch, and which one does the walking.
- Where answers are cached, and what decides how long they stay.
- The difference between a recursive query and an iterative one.

## Key ideas

- Your device asks a recursive resolver (often your ISP's or a public one). The resolver does the work of finding the answer.
- If it has nothing cached, the resolver asks a root server, which points to the TLD servers for `.com`; the TLD server points to the domain's authoritative name server, which holds the actual record.
- Every answer carries a TTL. Browsers, operating systems and resolvers cache it until the TTL runs out, which is why most lookups never leave the first hop.
- Short TTLs let you move traffic quickly (failover, blue-green). Long TTLs cut lookup load and latency. You cannot have both.

## Use it in an interview

When a design uses DNS to steer users to a region or to fail over, mention the TTL: "failover through DNS is only as fast as the TTL, and some clients ignore it, so I would keep it short and still expect a tail of slow movers."
