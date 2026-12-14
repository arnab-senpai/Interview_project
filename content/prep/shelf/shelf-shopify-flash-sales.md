---
id: shelf-shopify-flash-sales
title: Surviving Flashes of High-Write Traffic Using Scriptable Load Balancers (Part I)
track: shelf
kind: reading
minutes: 5
summary: A throttle and waiting room at the load balancer that protects checkout during flash sales.
sources:
- title: Emil Stolarsky, Surviving Flashes of High-Write Traffic Using Scriptable Load Balancers, Part I (Shopify Engineering, 2017)
  url: https://shopify.engineering/surviving-flashes-of-high-write-traffic-using-scriptable-load-balancers-part-i
lastVerified: '2026-12-14'
read:
  url: https://shopify.engineering/surviving-flashes-of-high-write-traffic-using-scriptable-load-balancers-part-i
  type: article
  publisher: Shopify Engineering
  authors: Emil Stolarsky
  year: 2017
  minutes: 15
  topics:
  - distributed-rate-limiter
  - l7-load-balancer
  designs:
  - ticket-booking
  weeks:
  - 10
---

## Why read it

Ticket booking under a flash sale is mostly about protecting the write path. Shopify's post shows a concrete answer: admit a fixed rate of shoppers into checkout at the edge, send the rest to a queue page, and let admitted users skip the throttle for the rest of their session.

## What to look for

- Why checkout, not browsing, was the bottleneck.
- How the throttle decides who gets in.
- What went wrong with the first version of the queue.

## Key ideas

- Each checkout step wrote to the same database record, so a flash sale produced a flood of writes the database could not absorb.
- The load balancer layer runs scripts on each request, so the team added a leaky-bucket throttle there that lets a fixed number of checkouts through per short period and sends the rest to a queue page.
- Admitted shoppers get a signed cookie that lets them through the throttle for the rest of their session, so nobody is thrown out mid-checkout.
- The queue page polls to try again. With random retries, some shoppers waited a very long time and missed the sale, which Part II addresses with a fairer, stateless queue.

## Use it in an interview

In ticket booking, put admission control in front of the inventory: "a waiting room at the edge admits users at the rate the booking service can handle and gives them a signed token; seat holds are short and expire." It turns a thundering herd into a steady stream.
