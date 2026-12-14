---
id: shelf-stripe-rate-limiters
title: Scaling your API with rate limiters
track: shelf
kind: reading
minutes: 5
summary: Stripe's four kinds of limiter and load shedder, and why they run all four at once.
sources:
- title: Paul Tarjan, Scaling your API with rate limiters (Stripe blog, 2017)
  url: https://stripe.com/blog/rate-limiters
lastVerified: '2026-12-14'
read:
  url: https://stripe.com/blog/rate-limiters
  type: article
  publisher: Stripe
  authors: Paul Tarjan
  year: 2017
  minutes: 12
  topics:
  - distributed-rate-limiter
  designs:
  - rate-limiter
  weeks:
  - 3
  - 5
---

## Why read it

Most rate-limiter answers stop at "token bucket in Redis." Stripe's post shows that a real API needs several limiters with different jobs: some protect against one user, others protect the whole fleet when it is overloaded. It gives you the vocabulary for a stronger rate-limiter design.

## What to look for

- The four limiters, and which ones act per user and which act on the whole fleet.
- The difference between rate limiting and load shedding.
- How they roll out a limiter without hurting real users.

## Key ideas

- A request rate limiter caps requests per user per second. It is the one everyone knows, built on a token bucket.
- A concurrent requests limiter caps how many requests a user has in flight at once, which protects expensive endpoints from a slow pile-up.
- A fleet usage load shedder keeps a share of capacity for critical traffic, rejecting less important requests when the fleet is near its limit.
- A worker utilization load shedder, the last line of defence, drops low-priority traffic first when individual workers are saturated.
- New limiters start in a dark mode that only logs what would have been blocked, and the team watches before turning them on.

## Use it in an interview

In the rate-limiter design, after the token bucket, add one sentence about load shedding: "per-user limits stop abuse; a separate shedder that drops low-priority work protects the fleet when everyone is legitimately busy." That separation is what lifts the answer.
