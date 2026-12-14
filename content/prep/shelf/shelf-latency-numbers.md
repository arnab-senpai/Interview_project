---
id: shelf-latency-numbers
title: Latency Numbers Every Programmer Should Know
track: shelf
kind: reading
minutes: 5
summary: The one table of orders of magnitude every estimate in a design round leans on.
sources:
- title: Latency Numbers Every Programmer Should Know (GitHub gist, after Jeff Dean and Peter Norvig)
  url: https://gist.github.com/jboner/2841832
lastVerified: '2026-12-14'
read:
  url: https://gist.github.com/jboner/2841832
  type: reference
  publisher: GitHub gist
  authors: Jeff Dean, Peter Norvig (compiled by Jonas Bonér)
  year: 2012
  minutes: 10
  topics:
  - numbers-that-matter
  weeks:
  - 1
  - 12
---

## Why read it

Every back-of-the-envelope estimate rests on a handful of ratios: memory is far faster than disk, a disk seek is far slower than a sequential read, and a round trip across an ocean costs more than almost anything inside a data centre. This gist is the table those ratios come from, and it is short enough to learn by heart.

## What to look for

- The gaps, not the exact numbers. Which rows are about a thousand times apart?
- Where a network round trip inside one data centre sits compared with a disk seek.
- How long it takes to read 1 MB from memory, from an SSD and from a spinning disk.

## Key ideas

- The figures are from around 2012 hardware. Treat each one as an order of magnitude, not a measurement.
- Main memory is roughly a hundred nanoseconds away; an SSD random read is in the tens to a hundred-plus microseconds; a disk seek is milliseconds.
- A round trip within one data centre is about half a millisecond; between continents it is well over 100 ms. Physics, not software, sets that floor.
- Reading sequentially is far cheaper than reading at random, on every kind of storage. This is why logs, LSM trees and batch jobs win.
- Compressing data before sending it over a slow network is often worth the CPU.

## Use it in an interview

When you size a cache or a database, say which row of this table you are using: "a cache hit is a memory read in the same data centre, so well under a millisecond; a miss adds a database read, a few milliseconds." Naming the order of magnitude out loud is what the interviewer is listening for.
