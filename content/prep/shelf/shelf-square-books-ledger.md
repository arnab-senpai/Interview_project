---
id: shelf-square-books-ledger
title: Books, an immutable double-entry accounting database service
track: shelf
kind: reading
minutes: 5
summary: 'A double-entry ledger as a service: entries that always balance, and mistakes fixed by new entries, never edits.'
sources:
- title: Łukasz Strzałkowski, Books, an immutable double-entry accounting database service (Square Developer blog, 2019)
  url: https://developer.squareup.com/blog/books-an-immutable-double-entry-accounting-database-service/
lastVerified: '2026-12-14'
read:
  url: https://developer.squareup.com/blog/books-an-immutable-double-entry-accounting-database-service/
  type: article
  publisher: Square Developer blog
  authors: Łukasz Strzałkowski
  year: 2019
  minutes: 20
  topics:
  - sql-acid-and-isolation
  designs:
  - payment-ledger
  weeks:
  - 11
---

## Why read it

The payment ledger design is about one rule: money is never created or lost, only moved. Square's post shows that rule built into a database service, with append-only entries, and explains the schema choices for a ledger running on a distributed SQL database.

## What to look for

- What double-entry means in their model, and what has to sum to zero.
- Why entries are never updated or deleted.
- The schema choices made to avoid hotspots.

## Key ideas

- Every movement of money is a journal entry that debits some books (accounts) and credits others. The amounts in each entry must sum to zero, so totals always reconcile.
- Entries are append-only. A mistake is corrected by writing a new entry that reverses or adjusts it, which keeps a full, auditable history.
- A book's balance is derived from its entries, so the balance can always be rebuilt and checked.
- It runs on a distributed SQL database. Keys are random ids rather than sequential numbers, so new writes spread across servers instead of piling on one.

## Use it in an interview

In the payment ledger design, state the invariants first: "double-entry, every transaction sums to zero, entries are immutable and corrections are new entries, balances are derived and periodically reconciled." Then design storage around those rules.
