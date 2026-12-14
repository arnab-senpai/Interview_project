---
id: shelf-crawl-quarter-billion
title: How to crawl a quarter billion webpages in 40 hours
track: shelf
kind: reading
minutes: 5
summary: 'A real crawler on 20 machines for under $600: partitioning by domain, politeness, and a Bloom filter with a catch.'
sources:
- title: Michael Nielsen, How to crawl a quarter billion webpages in 40 hours (2012)
  url: https://michaelnielsen.org/ddi/?p=70
lastVerified: '2026-12-14'
read:
  url: https://michaelnielsen.org/ddi/?p=70
  type: article
  publisher: Michael Nielsen's blog
  authors: Michael Nielsen
  year: 2012
  minutes: 25
  topics:
  - sharding-and-hot-keys
  designs:
  - web-crawler
  weeks:
  - 11
---

## Why read it

Most web crawler answers are diagrams. This is a working crawler, built by one person, with real numbers for machines, cost and speed, and an honest list of what he would change. It covers partitioning, politeness and de-duplication, the three things the crawler design asks about.

## What to look for

- How work was split across machines and threads.
- The politeness rules, and how they were enforced.
- The Bloom filter mistake a reader pointed out.

## Key ideas

- About 250 million pages in under 40 hours on 20 cloud machines, for under $600.
- Domains were assigned to machines by hashing the domain, and to threads the same way, so one domain is always handled by one thread and politeness is easy to enforce locally.
- The crawler respected robots.txt and waited at least 70 seconds between requests to the same domain.
- A Bloom filter tracked which URLs had been seen. A false positive means a new URL is wrongly treated as seen and never crawled, which a reader pointed out; storing all URLs exactly would avoid that.
- Crawl positions were kept in Redis, so the crawl could stop and resume.

## Use it in an interview

In the crawler design, say "partition the frontier by host so one worker owns each host and enforces politeness locally; de-duplicate URLs with a Bloom filter, accepting that a few URLs are skipped, or an exact set if every page matters."
