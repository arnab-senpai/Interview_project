---
id: shelf-timeouts-retries-jitter
title: Timeouts, retries, and backoff with jitter
track: shelf
kind: reading
minutes: 5
summary: How to pick timeouts, when retries help and when they cause the outage, and why backoff needs randomness.
sources:
- title: Marc Brooker, Timeouts, retries, and backoff with jitter (Amazon Builders' Library, 2019)
  url: https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter
lastVerified: '2026-12-14'
read:
  url: https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter
  type: article
  publisher: Amazon Builders' Library
  authors: Marc Brooker
  year: 2019
  minutes: 15
  topics:
  - idempotency-and-circuit-breakers
  weeks:
  - 4
---

## Why read it

The service-tier chapter says "add retries with backoff." This article explains the reasoning behind each part of that sentence: how AWS picks a timeout, why retries can multiply load during an outage, and why backoff without jitter still makes clients retry in waves.

## What to look for

- How a timeout value is chosen from measured latency, not guessed.
- How retries at several layers of a call stack multiply.
- What jitter does to a crowd of clients that all failed at the same moment.

## Key ideas

- Pick a timeout from the latency distribution of the downstream call, for example a high percentile, and accept that a small share of good calls will time out.
- Retries are selfish: they help one caller and add load to a server that may already be struggling. A retry at every layer of a five-layer stack can turn one user request into hundreds of backend calls.
- Exponential backoff spaces retries out. Adding jitter (a random part to each wait) spreads clients apart so they stop retrying in synchronised waves.
- Cap retries, retry only at one layer where you can, and only retry calls that are safe to repeat, which is where idempotency comes in.

## Use it in an interview

When you add retries, finish the sentence: "with capped exponential backoff and jitter, at one layer only, and only for idempotent calls." That one line answers the follow-up questions before they come.
