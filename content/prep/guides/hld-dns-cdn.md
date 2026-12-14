---
id: hld-dns-cdn
title: "DNS and CDN, on Thali's slow menus and its first outage"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 1 of the request path. How a phone turns a name into an address (DNS, caching and TTLs), how the answer can depend on where you are (GeoDNS, anycast), and how a CDN serves bytes from a city near the user instead of from your servers. Learned by fixing Thali's slow photo menus and its first regional outage."
sources:
  - { title: "RFC 1034 and RFC 1035, Domain names: concepts and implementation", url: "https://www.rfc-editor.org/rfc/rfc1034" }
  - { title: "RFC 2308, Negative caching of DNS queries", url: "https://www.rfc-editor.org/rfc/rfc2308" }
  - { title: "RFC 7871, Client subnet in DNS queries (EDNS Client Subnet)", url: "https://www.rfc-editor.org/rfc/rfc7871" }
  - { title: "RFC 9111, HTTP caching", url: "https://www.rfc-editor.org/rfc/rfc9111" }
  - { title: "RFC 5861, HTTP Cache-Control extensions for stale content (stale-while-revalidate, stale-if-error)", url: "https://www.rfc-editor.org/rfc/rfc5861" }
  - { title: "MDN, Cache-Control header", url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cache-Control" }
  - { title: "Amazon CloudFront docs, Using Origin Shield", url: "https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/origin-shield.html" }
  - { title: "Latency, size and traffic figures for Thali are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

You need chapter 2 (one server growing into many) and chapter 3 (back-of-envelope numbers). From here on, every HLD lesson grows the same product, **Thali**, one layer at a time, so each new idea lands on a system you already know. This lesson is layer 1: everything that happens before a request reaches a server you own.

## Meet Thali

Thali is a food-delivery app. A customer opens it, scrolls restaurants near them, orders, watches a rider bring the food, and pays. Restaurants receive orders on a tablet; riders carry a phone that reports where they are.

| Thali today | Number | Where it comes from |
|---|---|---|
| Daily active customers | 1 million | Planning figure for this course |
| App opens a day | 2 million (two per customer) | Lunch and dinner |
| Photos per session | about 100, 60 KB each | Menus are mostly pictures |
| API calls per session | about 40 | Lists, menus, cart, order |
| Servers | one cloud region, Mumbai | Where the company started |
| Customers | all over India | Delhi, Kolkata, Guwahati, Chennai |

Keep this table in mind. Every chapter adds a change request to it.

## The situation: menus are slow, and not for everyone

Support tickets pile up: "menu takes forever to load" from Kolkata and Guwahati, almost none from Mumbai. The servers look fine: CPU at 30%, no errors. The team measures one Kolkata phone on 4G opening a restaurant:

- The round trip from Kolkata to Mumbai is about 60 ms on a good 4G connection.
- Before the first byte of the menu arrives, the phone needs a DNS lookup, a TCP handshake, a TLS handshake and the request itself.
- Then it fetches 20 photos for the first screen, each a fresh request to Mumbai.

:::think
Before reading on: list everything that crosses the 60 ms gap before a Kolkata customer sees the first photo. Which of those trips could happen in Kolkata instead of Mumbai, and which must go to Mumbai no matter what?
:::

## Part 1: DNS, from a name to an address

A phone cannot connect to `api.thali.example`; it can only connect to an IP address. **DNS** (the Domain Name System) is the internet's directory: you give it a name, it gives you an address. It is not one server but a tree of them, each knowing a little:

- The **root** servers know who runs each top-level domain (`.com`, `.in`, `.example`).
- The **TLD** servers for `.example` know which servers are **authoritative** for `thali.example`.
- Thali's **authoritative** servers hold the real answer: `api.thali.example` is `203.0.113.10`.

Nobody walks that tree for every request. A **recursive resolver** (your ISP's, or a public one such as 1.1.1.1) walks it once and **caches** the answer. Every answer carries a **TTL** (time to live) in seconds: how long anyone may reuse it before asking again. The phone's own system caches it too.

Step through one lookup, and then a second customer in the same city:

```scene
dns-lookup
```

Here is the same thing in code. `resolve` asks the tree only when its cache has nothing fresh:

```python
from dataclasses import dataclass

@dataclass
class Answer:
    ip: str
    ttl_s: int

class Resolver:
    """A recursive resolver with a cache. `walk` stands in for root -> TLD -> authoritative."""

    def __init__(self, walk) -> None:
        self.walk = walk
        self.cache: dict[str, tuple[str, float]] = {}   # name -> (ip, expires_at)
        self.trips = 0                                  # how often we walked the tree

    def resolve(self, name: str, now: float) -> str:
        hit = self.cache.get(name)
        if hit and hit[1] > now:
            return hit[0]
        self.trips += 1
        ans = self.walk(name)
        self.cache[name] = (ans.ip, now + ans.ttl_s)
        return ans.ip

records = {"api.thali.example": Answer("203.0.113.10", ttl_s=300)}
r = Resolver(lambda name: records[name])
for t in range(0, 600, 10):                     # a lookup every 10 seconds for 10 minutes
    r.resolve("api.thali.example", now=t)
assert r.trips == 2                             # one walk per 300-second TTL, not 60
```

Sixty lookups, two walks. Caching is why DNS can serve the whole internet, and it is also the catch we meet in Part 3.

## Part 2: a CDN, so the bytes come from nearby

DNS saved one lookup. The bigger cost is everything after it: handshakes and 20 photos, each crossing 60 ms. You cannot make light faster, so the only fix is to answer **closer to the customer**.

A **CDN** (content delivery network) is a company that runs servers, called **edge** servers, in many cities, grouped in **PoPs** (points of presence). You point your photo hostname at the CDN; a Kolkata phone then talks to the Kolkata PoP. The first time anyone in Kolkata asks for a photo, the edge fetches it from your servers (the **origin**), keeps a copy, and serves every later request itself. That is a **pull** CDN: it fills itself on demand.

A real-world picture: a chain of local grocery stores. The factory (origin) is in one city. Each store keeps the popular items on the shelf; the first customer who asks for a rare item waits while the store orders it, and the next customer takes it off the shelf.

How does the edge know how long a copy stays good? Your origin says so, in the `Cache-Control` response header:

```text
Cache-Control: public, max-age=31536000, immutable      # a photo whose URL changes when the photo changes
Cache-Control: public, max-age=60, stale-while-revalidate=30   # a restaurant list that may be a minute old
Cache-Control: private, no-store                         # the customer's cart: never cache at the edge
```

Now count what the CDN saves the Kolkata customer. A fresh HTTPS connection costs one round trip for TCP and one for TLS 1.3, then one for the request:

```python
def first_byte_ms(rtt_ms: float, round_trips: int = 3) -> float:
    """TCP handshake + TLS 1.3 handshake + the request: three round trips on a new connection."""
    return rtt_ms * round_trips

origin_rtt = 60    # Kolkata phone -> Mumbai
edge_rtt = 12      # Kolkata phone -> Kolkata PoP

assert first_byte_ms(origin_rtt) == 180
assert first_byte_ms(edge_rtt) == 36

# 20 photos over 6 parallel connections: about 4 waves of one round trip each, once connected.
waves = -(-20 // 6)
photos_from_origin = first_byte_ms(origin_rtt) + waves * origin_rtt
photos_from_edge = first_byte_ms(edge_rtt) + waves * edge_rtt
assert (photos_from_origin, photos_from_edge) == (420, 84)
```

Roughly 420 ms becomes 84 ms for the first screen of photos, before counting download time. The API call for the menu still goes to Mumbai, but even that improves: the TLS handshake can end at the edge, which then reuses a warm connection to Mumbai.

The origin wins too. Thali's photo traffic is 2 million sessions times 100 photos times 60 KB, about **12 TB a day**:

```python
sessions = 2_000_000
photo_bytes_per_day = sessions * 100 * 60_000
assert photo_bytes_per_day == 12_000_000_000_000     # 12 TB

def origin_share(hit_ratio: float) -> float:
    return 1 - hit_ratio

# At a 95% edge hit ratio, Mumbai serves 0.6 TB a day instead of 12.
assert round(photo_bytes_per_day * origin_share(0.95) / 1e12, 1) == 0.6
```

### The change request that breaks the obvious version

Marketing wants a new photo of a restaurant's famous biryani to appear **today**. The team overwrites `/photos/r42/biryani.jpg` on the origin. Nothing changes for customers: every edge still holds the old image for a year, because that is what `max-age=31536000` said.

The obvious fix is to drop `max-age` to five minutes for every photo. It works, and it costs: every PoP now asks the origin again every five minutes for every popular photo, the hit ratio falls, and the 0.6 TB climbs back toward 12.

The fix the industry uses: **never change the bytes behind a URL. Change the URL.** Put a version or a content hash in the name, `/photos/r42/biryani.3f9a1c.jpg`. The menu API (short-lived, 60 seconds) points to the new name; the old file can stay cached forever because nobody asks for it any more. For the rare emergency (a wrong photo of the wrong restaurant), CDNs also offer a **purge** call that deletes a path from every edge.

### One miss per PoP is still a lot: the origin shield

The new biryani photo goes live at 8 pm. Thali's CDN has about 40 PoPs across India. Each PoP misses once and fetches from Mumbai, so a single new photo costs 40 origin fetches, and a menu with 30 new photos costs 1,200, all in the same minute. An **origin shield** is one extra cache layer, a regional PoP between the edges and the origin: edges that miss ask the shield, and only the shield asks the origin.

```python
def origin_fetches(pops: int, new_objects: int, shield: bool) -> int:
    return new_objects * (1 if shield else pops)

assert origin_fetches(40, 30, shield=False) == 1_200
assert origin_fetches(40, 30, shield=True) == 30
```

## Part 3: the outage, and what TTLs cost

Two months later the Mumbai region has a bad hour. Thali has built a standby copy of its API in Hyderabad, so the on-call engineer changes the DNS record for `api.thali.example` to Hyderabad's address within two minutes. Customers keep failing for another twenty.

:::think
The record changed in two minutes. Where were the other twenty minutes spent? Look at the TTL in the resolver code above, then guess what Thali had set it to.
:::

Every resolver and phone that cached the Mumbai address keeps using it until its TTL runs out. The record had a TTL of 3600 seconds (an hour), chosen long ago "to save DNS queries". In the worst case a customer looked it up a second before the change and holds the dead address for the whole hour.

```python
def worst_case_failover_s(ttl_s: int, change_s: int) -> int:
    """The time to change the record, plus a full TTL for someone who looked it up just before."""
    return change_s + ttl_s

assert worst_case_failover_s(3600, 120) == 3720
assert worst_case_failover_s(60, 120) == 180
```

So why not a 10-second TTL everywhere? Because a short TTL has costs too: every resolver asks your authoritative servers far more often, each phone pays a lookup more often (a cache miss costs tens of milliseconds), and some resolvers and apps ignore very low TTLs anyway and keep answers longer than you asked. Teams usually settle at 30 to 300 seconds for records they may need to move, and longer for records that never move. A planned move is easier: lower the TTL a day ahead, move, raise it again.

Two more ways the answer can depend on where you are:

- **GeoDNS**: the authoritative server answers differently by the asker's location, giving Delhi users a Delhi address and Chennai users a Chennai one. It sees the resolver's address, not the phone's, so a customer using a far-away public resolver can be sent to the wrong city; the **EDNS Client Subnet** extension lets the resolver pass on part of the customer's address to fix that.
- **Anycast**: many servers in many cities announce the **same IP address**, and the internet's routing sends each packet to the nearest one. Large DNS providers and CDNs use it; if a city's PoP dies, routing moves traffic to the next one in seconds, without waiting for any TTL.

:::qa
? Is a CDN only for images and files?
No, but those are its easiest win. A CDN can cache any response that is the same for many people, such as a restaurant list for one area, for a short time. Responses that differ per user (cart, orders, profile) are marked `private` or `no-store` and pass through. Even then the CDN helps by ending TLS near the user and keeping warm connections to the origin.
? What is the difference between a pull and a push CDN?
A pull CDN fetches from the origin on the first miss and caches what people actually ask for. A push CDN is loaded by you ahead of time, which suits large files you know will be wanted, such as an app update or a video. Most web products use pull.
? If DNS is cached for minutes, how do health checks help?
Managed DNS services can stop handing out an unhealthy address, but only new lookups see that. Clients holding the old answer keep using it until the TTL ends. That is why fast failover also relies on anycast, load balancers in front of servers, or clients that retry another address.
? What does "negative caching" mean?
A resolver also caches "this name does not exist" for a time set by the domain's SOA record. If you create a record right after someone asked for it, they may keep getting "no such name" until that negative TTL runs out.
? Does the CDN make the API faster too?
Partly. The handshakes end nearby, and the edge's connection to the origin is already open, so the API call saves round trips. The work the API does in Mumbai still costs what it costs; caching the response is a separate decision.
:::

## When not to use them

A CDN for a small internal tool used from one office adds a vendor, a bill and a second place to debug for no gain. Do not cache personal data at the edge, and do not put a long `max-age` on anything whose URL you cannot change. On DNS, do not use very low TTLs "just in case" on records that never move: you pay in lookups and latency for flexibility you never use.

:::exercise Size Thali's TTLs
Thali has three records. `photos.thali.example` points at the CDN and has never changed. `api.thali.example` must move to Hyderabad within 5 minutes during an outage, and it takes the on-call engineer up to 2 minutes to make the change. `status.thali.example` is a page you may move a few times a year with a week's notice. Pick a TTL for each and say why.
--- hint
Use the worst-case rule from Part 3: the time to change the record plus one full TTL must fit the target.
--- answer
- `api`: 5 minutes is 300 seconds; minus 120 seconds to make the change leaves 180, so the TTL must be at most 180 seconds. Pick 60 seconds to leave room for resolvers that hold answers a little longer than asked.
- `photos`: it never moves, so a long TTL such as 86,400 seconds (a day) saves lookups. If it ever must move, lower it a day ahead.
- `status`: moves are planned a week ahead, so a day-long TTL is fine; lower it to 60 seconds the day before a move.
:::

:::exercise Cache headers for four Thali responses
Choose a `Cache-Control` header for each, and say whether the CDN should cache it: the logo `/static/logo.8c1d.svg`; the list of restaurants open near a pincode; the customer's order history; a restaurant's menu, which owners edit a few times a day and which must show a price change within two minutes.
--- answer
- Logo with a hash in its name: `public, max-age=31536000, immutable`. A new logo gets a new name.
- Restaurants near a pincode: the same for everyone in that area, so the CDN can cache it briefly, keyed by pincode: `public, max-age=30, stale-while-revalidate=30`. Customers see a list at most about a minute old, and nobody waits for a refresh.
- Order history: personal, `private, no-store`. Never cached at the edge.
- Menu: `public, max-age=60, stale-while-revalidate=60`, so a price change shows within two minutes. If owners need it instant, purge the menu's URL when they save, or put a version number in the menu URL.
:::

:::exercise Write a tiny edge cache
Finish `EdgeCache.get`. It serves a fresh copy if it has one and otherwise fetches from the origin and stores the copy with the origin's `max_age`. Count origin fetches so the tests can check the hit ratio.
--- starter python
```python
class EdgeCache:
    def __init__(self, origin) -> None:
        self.origin = origin                 # origin(path) -> (body, max_age_s)
        self.store: dict[str, tuple[str, float]] = {}
        self.origin_fetches = 0

    def get(self, path: str, now: float) -> str:
        ...   # your code
```
--- examples
```python
def test_second_request_is_a_hit():
    """The second request within max-age does not reach the origin"""
    edge = EdgeCache(lambda p: ("img", 60))
    edge.get("/a.jpg", now=0)
    edge.get("/a.jpg", now=30)
    assert edge.origin_fetches == 1
```
--- tests
```python
def test_expired_copy_is_fetched_again():
    """After max-age the edge asks the origin again"""
    edge = EdgeCache(lambda p: ("img", 60))
    edge.get("/a.jpg", now=0)
    edge.get("/a.jpg", now=61)
    assert edge.origin_fetches == 2

def test_paths_are_cached_separately():
    """Each path has its own copy"""
    edge = EdgeCache(lambda p: (p, 60))
    assert edge.get("/a.jpg", now=0) == "/a.jpg"
    assert edge.get("/b.jpg", now=0) == "/b.jpg"
    assert edge.origin_fetches == 2

def test_zero_max_age_is_never_cached():
    """max-age 0 means every request goes to the origin"""
    edge = EdgeCache(lambda p: ("cart", 0))
    edge.get("/cart", now=0)
    edge.get("/cart", now=0)
    assert edge.origin_fetches == 2
```
--- answer
```python
class EdgeCache:
    def __init__(self, origin) -> None:
        self.origin = origin
        self.store: dict[str, tuple[str, float]] = {}
        self.origin_fetches = 0

    def get(self, path: str, now: float) -> str:
        hit = self.store.get(path)
        if hit and hit[1] > now:
            return hit[0]
        self.origin_fetches += 1
        body, max_age = self.origin(path)
        if max_age > 0:
            self.store[path] = (body, now + max_age)
        return body

edge = EdgeCache(lambda p: ("img", 60))
for t in range(0, 600, 5):
    edge.get("/a.jpg", now=t)
assert edge.origin_fetches == 10       # one fetch per minute, 120 requests
```
:::

## Your design toolbox

Added in this lesson:

- Answer as close to the user as you can: count round trips, then move the ones you can to a nearby edge.
- Cache what is the same for many people; say how long with `Cache-Control`; never cache what is personal.
- Never change the bytes behind a cached URL; version the URL instead, and keep purge for emergencies.
- A TTL is a promise that you cannot take back early: size it from how fast you must be able to move.

## Interview notes

### What to say in two minutes

"Clients resolve our hostnames through DNS. Records we may need to move, like the API, get a short TTL, 60 seconds, so a regional failover reaches clients in a couple of minutes; static records get long TTLs. Static assets and media go through a pull CDN with fingerprinted URLs and a one-year `max-age`, so invalidation is a new URL, and we put an origin shield in front of the origin to collapse misses. Cacheable API responses, like a list per area, get a short `max-age` with `stale-while-revalidate`. Personal data is `private`. For fast failover we rely on anycast at the CDN and DNS layer rather than on TTL expiry alone."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Short DNS TTL (30 to 60 s) | Fast failover and migrations | More queries to authoritative servers, more client lookups, some resolvers ignore it |
| Long DNS TTL (hours) | Fewer lookups | Slow, painful moves; an outage lasts up to the TTL |
| GeoDNS | Users sent to the nearest region | Sees the resolver, not the user, unless ECS; harder to reason about |
| Anycast | Nearest PoP by routing, failover in seconds | Needs your own network or a provider; a route can shift mid-connection |
| Long `max-age` + versioned URLs | Very high hit ratio, simple invalidation | Build step must fingerprint files; HTML or API that points to them must be short-lived |
| Short `max-age` | Fresh content | Lower hit ratio, more origin load |
| Origin shield | One origin fetch per object instead of one per PoP | An extra hop on a miss, extra cost |

### Follow-ups interviewers ask

- **"How do you invalidate a cached file?"** Versioned URLs first; purge API for emergencies; explain why purge everywhere is slow and rate-limited.
- **"What happens when the origin is down?"** `stale-if-error` lets edges keep serving the last good copy for a while.
- **"How does a user reach the nearest data centre?"** GeoDNS or latency-based DNS for regions, anycast for PoPs; mention the resolver-location problem and ECS.
- **"Your CDN bill is huge. What do you look at?"** Hit ratio, cache keys that include useless query strings or cookies (each variation is a separate copy), image sizes and formats.

### Numbers worth knowing

- Round trip across India on mobile: tens of milliseconds; to another continent: 150 to 250 ms. Treat as planning figures.
- A new HTTPS connection costs about 3 round trips before the first byte (TCP, TLS 1.3, request); TLS 1.2 costs one more.
- Hit ratios for versioned static files are usually very high; for short-lived API responses much lower. Always state your assumption.

### The staff-level edge

- Cache keys decide the hit ratio. A tracking parameter or a cookie in the key splits one object into thousands of copies.
- Thundering misses: a purge or a deploy that renames every file makes every PoP miss at once. Shield, stagger, or pre-warm.
- Multi-CDN for resilience means two sets of cache rules and two purge APIs; it is a real operational cost, not a checkbox.
