---
id: shelf-facebook-2021-outage
title: More details about the October 4 outage
track: shelf
kind: reading
minutes: 5
summary: How a backbone maintenance command took Facebook's DNS off the internet for about six hours.
sources:
- title: Santosh Janardhan, More details about the October 4 outage (Engineering at Meta, 2021)
  url: https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/
lastVerified: '2026-12-14'
read:
  url: https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/
  type: postmortem
  publisher: Engineering at Meta
  authors: Santosh Janardhan
  year: 2021
  minutes: 10
  topics:
  - dns-and-cdn
  - reliability-and-observability
  weeks:
  - 2
  - 8
---

## Why read it

This is the best real story of how DNS, routing and a health check combine into a global outage. It is short, and every step follows from a rule that looked sensible on its own. It also shows why recovery took hours even after the cause was known.

## What to look for

- The command that started it, and the audit tool that should have stopped it.
- Why the DNS servers withdrew their own routes, and why that was meant to be a safety feature.
- What slowed recovery once engineers knew what was wrong.

## Key ideas

- A routine command meant to check backbone capacity instead disconnected every data centre from the backbone. A bug in the audit tool let it through.
- Facebook's DNS servers stop advertising their addresses over BGP when they cannot reach the data centres, so that traffic goes to healthier sites. With every site unreachable, all of them withdrew, and the still-running DNS servers vanished from the internet.
- With DNS gone, internal tools that engineers needed to fix the network were unreachable too. People had to go to the data centres in person, through physical security built to be hard to get past.
- Turning everything back on at once risked power and cache surges, so traffic was restored in stages.

## Use it in an interview

Use it when you discuss health checks and failover: "an automatic 'remove myself when unhealthy' rule needs a floor, or a shared fault makes every node remove itself at once." It is also a good reason to keep out-of-band access to your own tooling.
