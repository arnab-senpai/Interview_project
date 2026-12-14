---
id: shelf-sre-cascading-failures
title: Addressing Cascading Failures
track: shelf
kind: reading
minutes: 5
summary: How overload spreads from one server to a whole service, and the defences that stop it.
sources:
- title: 'Google, Site Reliability Engineering, chapter 22: Addressing Cascading Failures'
  url: https://sre.google/sre-book/addressing-cascading-failures/
lastVerified: '2026-12-14'
read:
  url: https://sre.google/sre-book/addressing-cascading-failures/
  type: reference
  publisher: Google SRE book
  authors: Mike Ulrich
  year: 2016
  minutes: 45
  topics:
  - reliability-and-observability
  - idempotency-and-circuit-breakers
  weeks:
  - 8
---

## Why read it

Most of the outages on this shelf are cascading failures: one part slows, others pile on, and the whole thing falls over. This book chapter is the systematic version: the causes, how to recognise them, and a checklist of defences you can add to any design.

## What to look for

- The common causes: server overload, resource exhaustion, unavailable dependencies.
- How a cascade spreads when load from a failed server moves to the others.
- The defences: load shedding, graceful degradation, retry limits, deadlines.

## Key ideas

- When one server fails, its load moves to the rest, which may push them over their limit too. A cascade feeds itself.
- Overload shows up as running out of something: CPU, memory, threads, file descriptors, or a dependency's capacity. Queues hide it until latency explodes.
- Defences include rejecting work early when overloaded (load shedding), serving a cheaper answer (graceful degradation), limiting retries, and passing deadlines down the call chain so nobody works on a request the caller has already given up on.
- Test for it: push a test cluster past its limit and watch how it fails, so the real failure is not the first time.

## Use it in an interview

When you discuss failure, name two specific defences rather than "it's resilient": "servers shed load above 80% utilisation and return a degraded feed; deadlines propagate, so a request that has timed out upstream is dropped everywhere."
