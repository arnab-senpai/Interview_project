---
id: shelf-dynamodb-2015-outage
title: Summary of the Amazon DynamoDB service disruption (September 2015)
track: shelf
kind: reading
minutes: 5
summary: A brief network blip, metadata that had grown too large, and a retry storm that kept a service down for hours.
sources:
- title: Amazon Web Services, Summary of the Amazon DynamoDB Service Disruption and Related Impacts in the US-East Region (2015)
  url: https://aws.amazon.com/message/5467D2/
lastVerified: '2026-12-14'
read:
  url: https://aws.amazon.com/message/5467D2/
  type: postmortem
  publisher: Amazon Web Services
  year: 2015
  minutes: 20
  topics:
  - idempotency-and-circuit-breakers
  weeks:
  - 4
---

## Why read it

This postmortem is the clearest real example of a retry storm: a short disruption that should have healed in minutes, kept alive for hours because every server kept retrying a call that was already too slow. Read it right after the retries article.

## What to look for

- What had quietly grown over time, and why that mattered only during a disruption.
- How the retries kept the metadata service overloaded.
- The step that finally let the system recover.

## Key ideas

- Storage servers fetch their membership data (which partitions they own) from a metadata service. As customers adopted secondary indexes, that data had grown much larger for some servers.
- After a brief network disruption, many servers asked for their membership at once. Large responses took longer than the servers' time limit, so the requests failed and were retried.
- Those retries kept the metadata service saturated, so even healthy servers could not renew, and the error rate stayed high.
- Recovery came from pausing requests to the metadata service to break the loop, then adding capacity before letting them back.

## Use it in an interview

Use it when you explain why you would add a circuit breaker or a retry budget: "if every client keeps retrying a dependency that is overloaded, it never gets the breathing room to recover. A breaker stops calling for a while instead."
