---
id: shelf-github-2018-incident
title: October 21 post-incident analysis
track: shelf
kind: reading
minutes: 5
summary: A 43-second network cut, an automatic cross-country failover, and a day choosing data integrity over uptime.
sources:
- title: Jason Warner, October 21 post-incident analysis (GitHub blog, 2018)
  url: https://github.blog/news-insights/company-news/oct21-post-incident-analysis/
lastVerified: '2026-12-14'
read:
  url: https://github.blog/news-insights/company-news/oct21-post-incident-analysis/
  type: postmortem
  publisher: GitHub
  authors: Jason Warner
  year: 2018
  minutes: 25
  topics:
  - replication-and-consensus
  - cap-and-pacelc
  weeks:
  - 5
  - 6
---

## Why read it

This is the clearest real case of the CAP trade-off being made by people, not by a diagram. Automatic failover moved GitHub's primary databases to the other coast during a brief partition. Both sides then held writes the other lacked, and GitHub chose a long degraded period over losing anyone's data.

## What to look for

- What the failover tool did during the 43 seconds, and why it was allowed to.
- Why failing straight back was not safe.
- Why the new topology was too slow for the applications.

## Key ideas

- Maintenance cut the link between the East Coast hub and the main data centre for 43 seconds. The failover tool, which runs its own consensus, promoted database primaries on the West Coast.
- The East Coast had a few seconds of writes that never replicated west; the West Coast then took about 30 to 40 minutes of new writes. Neither side had everything.
- Applications ran in the East but now had to cross the country for every write, which made the site too slow to use normally.
- GitHub paused some features, restored from backups and replayed the missing writes, and took about a day to return to normal, rather than discard data to recover faster.
- Afterwards they changed failover so it would not promote primaries across regions automatically.

## Use it in an interview

Use it to show that "pick AP or CP" is a decision about a real failure: "during a partition, automatic failover can create two histories. I would rather refuse writes in one region for a while than reconcile two divergent primaries."
