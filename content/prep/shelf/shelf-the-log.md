---
id: shelf-the-log
title: 'The Log: What every software engineer should know about real-time data''s unifying abstraction'
track: shelf
kind: reading
minutes: 5
summary: 'The essay behind Kafka: an append-only, ordered log as the backbone that connects every system.'
sources:
- title: 'Jay Kreps, The Log: What every software engineer should know about real-time data''s unifying abstraction (LinkedIn Engineering, 2013)'
  url: https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying
lastVerified: '2026-12-14'
read:
  url: https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying
  type: article
  publisher: LinkedIn Engineering
  authors: Jay Kreps
  year: 2013
  minutes: 60
  topics:
  - kafka-event-streaming
  - outbox-and-cdc
  weeks:
  - 7
---

## Why read it

Week 7 is about queues, streams and change data capture. This long essay, by one of Kafka's creators, explains the single idea underneath all three: an ordered, append-only log that many readers consume at their own pace. Read the first two parts; the rest is optional.

## What to look for

- What Kreps means by a "log", and how it differs from an application's text logs.
- How databases already use a log internally, and what changes when you expose it.
- Why a central log replaces many point-to-point pipelines between systems.

## Key ideas

- A log is an append-only sequence of records, ordered by position. Each reader remembers how far it has read, so readers are independent of each other and of the writer.
- If replicas apply the same log in the same order, they end up in the same state. That is the core of database replication and of state machine replication in consensus.
- Every system that needs another's data (search index, cache, warehouse) can subscribe to one shared log instead of having a custom pipeline per pair, turning many integrations into one per system.
- Logs also give buffering: a slow consumer falls behind and catches up later without slowing the producer.

## Use it in an interview

When you put a stream between services, say what the log gives you: "an ordered, replayable record of changes; each consumer tracks its own offset, so we can add a new consumer later and replay history into it." That is stronger than "we add Kafka for decoupling."
