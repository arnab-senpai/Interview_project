---
id: shelf-slack-2021-outage
title: Slack's Outage on January 4th 2021
track: shelf
kind: reading
minutes: 5
summary: A cloud network bottleneck, a web tier that scaled the wrong way, and a provisioning service that could not keep up.
sources:
- title: Laura Nolan, Slack's Outage on January 4th 2021 (Slack Engineering, 2021)
  url: https://slack.engineering/slacks-outage-on-january-4th-2021/
lastVerified: '2026-12-14'
read:
  url: https://slack.engineering/slacks-outage-on-january-4th-2021/
  type: postmortem
  publisher: Slack Engineering
  authors: Laura Nolan
  year: 2021
  minutes: 15
  topics:
  - l7-load-balancer
  - reliability-and-observability
  weeks:
  - 3
  - 8
---

## Why read it

The first working day after the holidays, Slack's traffic surged and a piece of cloud networking they did not run themselves started dropping packets. The interesting part is what their own systems did next: autoscaling and load balancer health checks reacted to the symptoms and made the recovery harder.

## What to look for

- The first fault, and why it sat outside Slack's own systems.
- What the autoscaler concluded from the web tier's metrics, and why that was the wrong conclusion.
- Why bringing up many new servers at once was itself a problem.

## Key ideas

- An overloaded AWS Transit Gateway dropped packets between parts of Slack's network.
- Packet loss made requests slow. Web servers sat waiting on the network, so CPU use fell, and the autoscaler scaled the tier down just as load was arriving.
- Later, a huge burst of new instances hit limits in the provisioning service, so many came up broken or late.
- Load balancers saw many unhealthy backends and the effective capacity shrank further.
- Fixes included scaling on better signals, raising and testing provisioning limits, and pre-scaling for known peaks.

## Use it in an interview

When you add autoscaling to a design, say what it scales on and how it can be fooled: "CPU drops when we are blocked on the network, so I would also watch request latency and queue depth, and keep a floor on instance count."
