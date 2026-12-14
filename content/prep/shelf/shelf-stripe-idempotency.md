---
id: shelf-stripe-idempotency
title: Designing robust and predictable APIs with idempotency
track: shelf
kind: reading
minutes: 5
summary: Why a client cannot know if a failed request ran, and how idempotency keys make a retry safe.
sources:
- title: Brandur Leach, Designing robust and predictable APIs with idempotency (Stripe blog, 2017)
  url: https://stripe.com/blog/idempotency
lastVerified: '2026-12-14'
read:
  url: https://stripe.com/blog/idempotency
  type: article
  publisher: Stripe
  authors: Brandur Leach
  year: 2017
  minutes: 12
  topics:
  - idempotency-and-circuit-breakers
  designs:
  - payment-ledger
  weeks:
  - 4
  - 11
---

## Why read it

This is the article most engineers learned idempotency keys from. It starts from the problem every network call has (a request can fail before, during or after the server did the work) and shows how a key chosen by the client lets the server answer "I already did that" instead of charging twice.

## What to look for

- The three places a request can fail, and which one is the dangerous one.
- Who generates the key and what the server stores against it.
- How retries on the client side are spaced.

## Key ideas

- A request can fail while connecting, while the server is working, or after the server finished but before the reply arrived. The client cannot tell the last two apart.
- GET and DELETE are naturally idempotent. A POST that creates a charge is not, so the client sends a unique idempotency key with it.
- The server records the key with the result of the first request. A retry with the same key gets the stored result back and does no new work.
- Clients retry with exponential backoff and jitter, so a recovering server is not hit by a wall of retries.

## Use it in an interview

In any design that moves money or creates orders, say where the key lives and for how long: "the client sends an idempotency key; we store key to result with a TTL of a day, inside the same transaction as the write, so a retry returns the first answer."
