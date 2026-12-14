---
id: shelf-dropbox-sync-engine
title: Rewriting the heart of our sync engine
track: shelf
kind: reading
minutes: 5
summary: Why Dropbox rewrote its sync engine around stable file ids and stronger guarantees, and how they tested it.
sources:
- title: Sujay Jayakar, Rewriting the heart of our sync engine (Dropbox Tech blog, 2020)
  url: https://dropbox.tech/infrastructure/rewriting-the-heart-of-our-sync-engine
lastVerified: '2026-12-14'
read:
  url: https://dropbox.tech/infrastructure/rewriting-the-heart-of-our-sync-engine
  type: article
  publisher: Dropbox Tech blog
  authors: Sujay Jayakar
  year: 2020
  minutes: 30
  topics:
  - replication-and-consensus
  designs:
  - file-sync
  weeks:
  - 10
---

## Why read it

The file sync design looks simple until two devices edit and move things offline. This post explains what was wrong with Dropbox's original data model, what the rewrite guarantees, and how they test sync with randomised simulations that can replay any failure from a seed.

## What to look for

- What the old data model lacked, and why that made bugs unfixable one by one.
- The example of two conflicting folder moves.
- How deterministic simulation testing works.

## Key ideas

- The original engine had no stable identity for files across moves and weak consistency guarantees between client and server, so whole classes of bugs could not be fixed incrementally.
- The new engine gives files and folders globally unique ids, keeps client and server views consistent, and makes moves atomic however large the folder.
- Concurrent offline moves can create a cycle (A into B, B into A). The new engine refuses to create one, keeps the original folders, and the result depends on which move reaches the server first, instead of duplicating folders.
- Most of the engine's logic runs on one control thread with deterministic scheduling, so random test scenarios replay exactly from a seed. They run millions of such scenarios every day.

## Use it in an interview

In the file sync design, say how you identify files and handle conflicts: "every file has a stable id, so a rename is a metadata change, not a delete and upload; conflicting edits create a conflicted copy, and moves are checked for cycles on the server."
