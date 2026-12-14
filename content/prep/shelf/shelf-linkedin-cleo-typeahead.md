---
id: shelf-linkedin-cleo-typeahead
title: 'Cleo: the open source technology behind LinkedIn''s typeahead search'
track: shelf
kind: reading
minutes: 5
summary: 'Prefix indexes, Bloom filters and a forward index: how LinkedIn answers typeahead in about 20 ms.'
sources:
- title: 'LinkedIn Engineering, Cleo: the open source technology behind LinkedIn''s typeahead search (2012)'
  url: https://engineering.linkedin.com/open-source/cleo-open-source-technology-behind-linkedins-typeahead-search
lastVerified: '2026-12-14'
read:
  url: https://engineering.linkedin.com/open-source/cleo-open-source-technology-behind-linkedins-typeahead-search
  type: article
  publisher: LinkedIn Engineering
  year: 2012
  minutes: 10
  designs:
  - typeahead
  weeks:
  - 9
---

## Why read it

The typeahead design usually ends with "a trie." This short post shows a production design that does not use one: an inverted index on short prefixes, a Bloom filter to discard most candidates cheaply, and a forward index to confirm the rest. It also covers personal results, such as people in your network.

## What to look for

- The three structures a query passes through, in order.
- Why a Bloom filter sits between the index lookup and the final check.
- How the "people in your network" typeahead differs from the general one.

## Key ideas

- Results can match on any word of the item and in any order ("partial, out-of-order" matching), which a single prefix trie does not give you directly.
- Each partition keeps an inverted index from short prefixes (up to a few characters) to the items that contain a word starting with them.
- Candidates are filtered with a Bloom filter per item, which quickly rejects items that cannot match the full query, and survivors are checked against a forward index that stores each item's actual terms.
- For the network typeahead, the candidate set is first narrowed to the user's connections (an adjacency list), then filtered and ranked by scores computed offline.
- New items become searchable immediately, and the network typeahead answered in about 20 ms on average.

## Use it in an interview

In the typeahead design, say how matching and ranking split: "a prefix index finds candidates, a cheap filter removes most of them, and ranking uses scores computed offline. Personal results narrow the candidates to the user's own graph first."
