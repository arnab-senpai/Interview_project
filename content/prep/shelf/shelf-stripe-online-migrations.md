---
id: shelf-stripe-online-migrations
title: Online migrations at scale
track: shelf
kind: reading
minutes: 5
summary: How Stripe moved hundreds of millions of subscriptions to a new table while the API kept running.
sources:
- title: Jacqueline Xu, Online migrations at scale (Stripe blog, 2017)
  url: https://stripe.com/blog/online-migrations
lastVerified: '2026-12-22'
read:
  url: https://stripe.com/blog/online-migrations
  type: article
  publisher: Stripe
  authors: Jacqueline Xu
  year: 2017
  minutes: 12
  topics:
  - sql-acid-and-isolation
  weeks:
  - 5
---

## Why read it

Changing where data lives is easy to draw and hard to do while people are paying with it. This is a clear account of a team doing it on a payment system, one reversible step at a time. The order of the steps is what you will reuse.

## What to look for

- What made the old layout slow, and why a separate table helps.
- The order in which writes and reads move over, and what stays possible after each step.
- How they found out that the new path gives the same answers as the old one.

## Key ideas

- Subscriptions used to be a list inside each customer's record, so every change to one rewrote the whole customer. They wanted a table of their own.
- The plan has four steps: write to both places and copy the old records, move all reads to the new table, move all writes, and delete the old data.
- The copying was planned outside the live database: a batch job on a snapshot listed what was missing, and ran again afterwards to confirm that nothing was left.
- For a while, reads ran on both paths side by side, and an alert went off when the answers differed.
- Leftover uses of the old list were made to fail loudly, and the code was changed in many small steps.

## Use it in an interview

When a design has to change its database or its schema, say the order out loud: "write to both, copy the old rows in batches, compare the reads, switch the reads, then stop the old writes and clean up." Add what you would watch at each step, and until when you can still go back.
