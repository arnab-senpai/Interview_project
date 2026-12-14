---
id: shelf-slack-realtime-messaging
title: Real-time Messaging
track: shelf
kind: reading
minutes: 5
summary: How Slack pushes every message to millions of open WebSocket connections, server by server.
sources:
- title: Sameera Thangudu, Real-time Messaging (Slack Engineering, 2023)
  url: https://slack.engineering/real-time-messaging/
lastVerified: '2026-12-14'
read:
  url: https://slack.engineering/real-time-messaging/
  type: article
  publisher: Slack Engineering
  authors: Sameera Thangudu
  year: 2023
  minutes: 12
  topics:
  - realtime-transport-protocols
  designs:
  - chat
  weeks:
  - 2
  - 8
---

## Why read it

The transport chapter compares polling, SSE and WebSockets. This article shows what it takes to run WebSockets for real at Slack's size: which servers hold connections, which hold channel state, and how a message finds every subscriber. It is close to the reference answer for the chat design.

## What to look for

- The two kinds of server: one that holds user connections, one that holds channel state.
- How a channel is assigned to a server, and what happens when that server dies.
- The path a message takes from sender to every online member.

## Key ideas

- Every client keeps one persistent WebSocket to a nearby gateway server, which knows which channels that user subscribes to.
- Channel servers hold channel state in memory. Each channel maps to one channel server through consistent hashing, so any component can work out where a channel lives.
- A sent message goes to the channel's server, which fans it out to the gateway servers that have subscribers for that channel; they push it down the open sockets.
- A separate service manages the hash ring and replaces unhealthy channel servers quickly. Losing one moves only its channels.

## Use it in an interview

In a chat design, split "who is connected where" from "who is in which channel" the same way, and say how you route between them: "connection servers are stateless apart from their sockets; channel ownership is a consistent-hash lookup, so a failed node only moves its share."
