---
id: shelf-cloudflare-2019-outage
title: Details of the Cloudflare outage on July 2, 2019
track: shelf
kind: reading
minutes: 5
summary: One regular expression, pushed to every server at once, used all the CPU for 27 minutes.
sources:
- title: John Graham-Cumming, Details of the Cloudflare outage on July 2, 2019 (Cloudflare blog, 2019)
  url: https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/
lastVerified: '2026-12-14'
read:
  url: https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/
  type: postmortem
  publisher: Cloudflare blog
  authors: John Graham-Cumming
  year: 2019
  minutes: 30
  topics:
  - reliability-and-observability
  weeks:
  - 8
---

## Why read it

A model postmortem: detailed, honest, and with a clear list of contributing causes. The technical bug (a regex that backtracks) is interesting, but the lesson for design rounds is about rollout: a config change went everywhere in seconds, without the staged rollout that code changes got.

## What to look for

- Why this change skipped the staged rollout.
- How one rule could use all the CPU on every machine.
- The full list of fixes, not only the regex one.

## Key ideas

- A new firewall rule contained a regular expression that backtracked heavily on some inputs, driving CPU to nearly 100% on the machines serving web traffic worldwide.
- Firewall rules were pushed through a global configuration system that reaches every server in seconds, which is a feature for responding to attacks. Software releases went through staged rollouts; rule changes did not.
- A protection that would have limited the regex's CPU use had been removed some weeks earlier during a refactor.
- Traffic recovered within minutes of turning the firewall off globally. The outage lasted 27 minutes.
- Fixes included staged rollout for rule changes, a regex engine that cannot backtrack catastrophically, and performance tests for rules.

## Use it in an interview

When your design has a config or feature-flag system, say how changes roll out: "config changes are canaried like code: one region, watch error rate and CPU, then everywhere. Fast global push is kept for emergencies with a kill switch."
