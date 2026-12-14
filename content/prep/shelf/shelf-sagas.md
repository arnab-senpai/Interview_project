---
id: shelf-sagas
title: Sagas
track: shelf
kind: reading
minutes: 5
summary: 'The 1987 paper that named the saga: a long transaction split into steps, each with a compensating step.'
sources:
- title: Hector Garcia-Molina and Kenneth Salem, Sagas (ACM SIGMOD, 1987)
  url: https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf
lastVerified: '2026-12-14'
read:
  url: https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf
  type: paper
  publisher: ACM SIGMOD
  authors: Hector Garcia-Molina, Kenneth Salem
  year: 1987
  minutes: 45
  topics:
  - distributed-transactions-saga
  designs:
  - ticket-booking
  - payment-ledger
  weeks:
  - 7
  - 10
---

## Why read it

Every microservices article on sagas traces back here. The paper is about long-lived transactions inside one database, not services, but the idea is the same and stated more precisely: if you cannot hold locks for the whole workflow, commit each step and know how to undo it.

## What to look for

- Why long-lived transactions are a problem for a database.
- What a compensating transaction must and must not do.
- The difference between backward and forward recovery.

## Key ideas

- A transaction that runs for a long time holds locks and blocks others, and is more likely to be aborted part way.
- A saga is a sequence of smaller transactions T1, T2, ..., Tn, each committed on its own, so others can see the intermediate results.
- Each step Ti has a compensating transaction Ci that semantically undoes it (refund a payment, release a seat). It does not need to restore the exact earlier state, only an acceptable one.
- If step k fails, the system runs Ck-1 ... C1 in reverse (backward recovery), or, with save points, retries and continues forward.
- Because steps commit separately, other work can see a half-finished saga. The application has to tolerate that.

## Use it in an interview

When a workflow spans services (book seat, charge card, send ticket), say "a saga: each step commits locally and has a compensating action; an orchestrator records progress so it can resume or compensate after a crash." Then name what users might briefly see, such as a held seat.
