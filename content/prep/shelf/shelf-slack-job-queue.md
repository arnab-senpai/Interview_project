---
id: shelf-slack-job-queue
title: Scaling Slack's Job Queue
track: shelf
kind: reading
minutes: 5
summary: How an in-memory queue failed when memory ran out, and why Slack put Kafka in front of it rather than replace it.
sources:
- title: Saroj Yadav, Matthew Smillie, Mike Demmer and Tyler Johnson, Scaling Slack's Job Queue (Slack Engineering, 2017)
  url: https://slack.engineering/scaling-slacks-job-queue/
lastVerified: '2026-12-14'
read:
  url: https://slack.engineering/scaling-slacks-job-queue/
  type: article
  publisher: Slack Engineering
  authors: Saroj Yadav, Matthew Smillie, Mike Demmer, Tyler Johnson
  year: 2017
  minutes: 15
  topics:
  - kafka-event-streaming
  designs:
  - notification-system
  weeks:
  - 7
  - 8
---

## Why read it

The notification system design needs a job queue that survives spikes. Slack's queue handles message posts, push notifications and more, and this post starts from an outage where the queue itself broke. Their fix, a durable log in front of the existing queue, is a practical middle path.

## What to look for

- What happened when the in-memory queue hit its memory limit.
- Why they kept the existing queue instead of replacing it.
- What the two new services do.

## Key ideas

- Jobs were enqueued into Redis and taken by workers. When a database problem slowed workers, the queue grew until Redis ran out of memory; then nothing could be enqueued, and even dequeuing failed, so the queue stayed stuck after the database recovered.
- Rather than rewrite everything, they put Kafka in front of Redis: jobs are written to Kafka first, which is durable and can buffer far more on disk.
- A small service accepts jobs over HTTP and writes them to Kafka, favouring low latency and availability.
- A relay service moves jobs from Kafka into Redis at a controlled rate, with locks so each partition has one owner, so Redis only holds what workers can take soon.

## Use it in an interview

When your design has a work queue, plan for the queue filling up: "the queue buffers on disk, not in memory, and the hand-off to workers is rate-limited, so a slow dependency makes jobs late, not lost." That is the lesson of this post in one sentence.
