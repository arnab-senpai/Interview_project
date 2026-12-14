---
id: shelf-s3-2017-outage
title: Summary of the Amazon S3 service disruption (February 2017)
track: shelf
kind: reading
minutes: 5
summary: One mistyped input removed too many servers, and core subsystems that had not restarted in years took hours to come back.
sources:
- title: Amazon Web Services, Summary of the Amazon S3 Service Disruption in the Northern Virginia (US-EAST-1) Region (2017)
  url: https://aws.amazon.com/message/41926/
lastVerified: '2026-12-14'
read:
  url: https://aws.amazon.com/message/41926/
  type: postmortem
  publisher: Amazon Web Services
  year: 2017
  minutes: 10
  topics:
  - reliability-and-observability
  weeks:
  - 8
---

## Why read it

It is short, and it teaches three lessons at once: tools need guard rails, a restart you never practise will be slow, and your status page must not depend on the thing it reports on.

## What to look for

- What the command was meant to do, and what it did.
- Why the two subsystems had to restart fully, and why that was slow.
- What AWS changed in the tool.

## Key ideas

- An engineer following a runbook entered one input wrong and removed far more servers than intended from two S3 subsystems in one region.
- The index subsystem holds the metadata and location of every object, so without it no GET, LIST, PUT or DELETE works. The placement subsystem, which allocates storage for new objects, depends on it.
- Both needed a full restart. S3 had grown a lot, and these subsystems had not been fully restarted in the larger regions for years, so the restart and its safety checks took hours.
- The AWS status dashboard itself depended on S3, so for a while it could not show the outage.
- The tool now removes capacity slowly and refuses to take a subsystem below its minimum, and work to split the index into smaller cells was prioritised.

## Use it in an interview

When you mention operations, add guard rails: "admin tools have rate limits and minimum-capacity checks, and we split large services into cells so a mistake hits one cell, not the region."
