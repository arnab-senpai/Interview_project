---
id: shelf-uber-h3
title: 'H3: Uber''s Hexagonal Hierarchical Spatial Index'
track: shelf
kind: reading
minutes: 5
summary: Why Uber buckets the map into hexagons at 16 resolutions for pricing and dispatch.
sources:
- title: 'Isaac Brodsky, H3: Uber''s Hexagonal Hierarchical Spatial Index (Uber blog, 2018)'
  url: https://www.uber.com/blog/h3/
lastVerified: '2026-12-14'
read:
  url: https://www.uber.com/blog/h3/
  type: article
  publisher: Uber Engineering
  authors: Isaac Brodsky
  year: 2018
  minutes: 15
  topics:
  - sharding-and-hot-keys
  designs:
  - ride-hailing
  weeks:
  - 11
---

## Why read it

The ride hailing design needs a way to find nearby drivers and to measure supply and demand by area. Geohashes and quadtrees are the usual answers; H3 is Uber's own, and the post explains clearly why hexagons work better for this kind of analysis.

## What to look for

- Why hexagons rather than squares or triangles.
- How the resolutions nest, and where they do not nest exactly.
- What Uber uses the cells for.

## Key ideas

- A hexagon's neighbours are all the same distance from its centre. A square has two kinds of neighbour (edge and corner), which complicates anything that looks at "nearby" areas.
- H3 has 16 resolutions; each finer cell has about one seventh of the area of its parent.
- Hexagons cannot be split exactly into smaller hexagons, so children only approximately cover their parent. That trade-off is accepted for the even neighbour distances.
- Uber counts events such as ride requests and available drivers per cell to set prices and guide dispatch.

## Use it in an interview

In ride hailing, say how you index locations: "drivers report positions every few seconds; we bucket them into cells (geohash or H3), keep a cell-to-drivers map in memory, and search the rider's cell and its ring of neighbours." Mention H3's equal-distance neighbours if asked why hexagons.
