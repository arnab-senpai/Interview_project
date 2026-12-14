---
id: shelf-debezium-outbox
title: Reliable Microservices Data Exchange With the Outbox Pattern
track: shelf
kind: reading
minutes: 5
summary: Write the event to an outbox table in the same transaction, then stream it out with change data capture.
sources:
- title: Gunnar Morling, Reliable Microservices Data Exchange With the Outbox Pattern (Debezium blog, 2019)
  url: https://debezium.io/blog/2019/02/19/reliable-microservices-data-exchange-with-the-outbox-pattern/
lastVerified: '2026-12-14'
read:
  url: https://debezium.io/blog/2019/02/19/reliable-microservices-data-exchange-with-the-outbox-pattern/
  type: article
  publisher: Debezium blog
  authors: Gunnar Morling
  year: 2019
  minutes: 20
  topics:
  - outbox-and-cdc
  weeks:
  - 7
---

## Why read it

The outbox chapter explains why "write to the database, then publish to Kafka" can lose or invent events. This post shows the full pattern with a real CDC tool: the event table, what goes in each row, and how the connector turns rows into messages.

## What to look for

- The dual-write problem the pattern solves.
- The columns of the outbox table, and what each is for.
- What consumers still have to handle.

## Key ideas

- Updating your database and publishing a message are two separate writes. If the service crashes between them, one happens without the other.
- Instead, the service writes its business change and an event row to an outbox table in one local transaction, so both happen or neither does.
- A change data capture tool reads the database's log, sees new outbox rows, and publishes them to a topic chosen from the row (for example by aggregate type), keyed by the aggregate id so events for one entity stay in order.
- Outbox rows can be deleted right after insertion; the CDC tool reads the insert from the log anyway, so the table does not grow.
- Delivery is at least once, so consumers must ignore duplicates, for example by remembering the event ids they have processed.

## Use it in an interview

When a design updates a database and notifies other services, say "outbox plus CDC, so the event is committed with the data; consumers are idempotent because delivery is at least once." It closes the most common hole in event-driven designs.
