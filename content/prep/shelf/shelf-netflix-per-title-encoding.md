---
id: shelf-netflix-per-title-encoding
title: Per-Title Encode Optimization
track: shelf
kind: reading
minutes: 5
summary: Why one bitrate ladder for every video wastes bandwidth, and how Netflix picks a ladder per title.
sources:
- title: Netflix Technology Blog, Per-Title Encode Optimization (2015)
  url: https://netflixtechblog.com/per-title-encode-optimization-7e99442b62a2
lastVerified: '2026-12-14'
read:
  url: https://netflixtechblog.com/per-title-encode-optimization-7e99442b62a2
  type: article
  publisher: Netflix Technology Blog
  year: 2015
  minutes: 15
  topics:
  - dns-and-cdn
  designs:
  - video-streaming
  weeks:
  - 10
---

## Why read it

The video streaming design spends most of its time on upload and the CDN. The encoding step is where a lot of the cost and quality is decided, and this post explains it with one clear idea, the bitrate ladder, which you can drop into your answer.

## What to look for

- What a bitrate ladder is and how a player uses it.
- Why a single ladder suits some titles badly.
- How the per-title ladder is chosen.

## Key ideas

- Adaptive streaming encodes each video at several resolution and bitrate pairs (the ladder). The player switches between them as bandwidth changes.
- One fixed ladder for the whole catalogue wastes bits on simple content, such as animation, and still looks blocky on complex, grainy content at the top rate.
- Netflix encodes each title at many trial settings, measures quality, and picks the ladder points close to the best quality-for-bitrate curve for that title.
- For some titles this cut the top bitrate by about 20% with similar visual quality, which means less bandwidth for users and the CDN.

## Use it in an interview

In the video design, add one sentence about encoding: "each upload is transcoded into a ladder of renditions, and the ladder is tuned per title from trial encodes; the player picks a rendition per segment from measured bandwidth." It shows you know where the bytes come from.
