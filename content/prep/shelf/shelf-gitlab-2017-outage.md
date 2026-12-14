---
id: shelf-gitlab-2017-outage
title: Postmortem of database outage of January 31
track: shelf
kind: reading
minutes: 5
summary: A replica rebuild on the wrong host, and five backup methods that turned out not to work.
sources:
- title: GitLab, Postmortem of database outage of January 31 (2017)
  url: https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/
lastVerified: '2026-12-14'
read:
  url: https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/
  type: postmortem
  publisher: GitLab
  year: 2017
  minutes: 25
  topics:
  - replication-and-consensus
  weeks:
  - 5
---

## Why read it

It is the most honest public postmortem on backups. A tired engineer wiped the primary database while trying to rebuild a lagging replica, and then the team found out, one by one, that their backups were broken or missing. It is a lesson in why replication is not a backup and why restores must be tested.

## What to look for

- Why the replica needed rebuilding in the first place.
- Each backup method they had, and why each one failed or was out of date.
- What they lost, and what they changed.

## Key ideas

- A load spike made replication lag until the replica needed write-ahead log segments the primary had already removed, so it had to be rebuilt by hand.
- During the rebuild, the data directory was wiped on the primary instead of the replica.
- The regular database dumps had been failing silently: the job used an older tool version than the database, and the failure emails were being rejected. Disk snapshots were not enabled for the database servers.
- They restored from a copy about six hours old, so roughly six hours of database changes were lost. Git repositories were not affected.
- Fixes included more frequent snapshots, automated restore tests and a clear owner for data durability.

## Use it in an interview

When the interviewer asks how you protect data, separate the two: "replicas protect against a machine failing; backups protect against us deleting or corrupting data, which replicas copy faithfully. And a backup you have never restored is a hope, not a backup."
