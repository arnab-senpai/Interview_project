---
id: hld-gateway-rate-limiting
title: "API gateway and rate limiting, on Thali's OTP bill and a scraper"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 2, second half: the front door that every request passes. What an API gateway is for (and not for), and rate limiting from the ground up: fixed windows and their boundary burst, sliding windows, the token bucket, which key to limit by, and how to count across many gateway servers with Redis without making Redis the new outage. Learned by stopping an OTP-SMS attack and a scraper at Thali."
sources:
  - { title: "Stripe engineering blog, Scaling your API with rate limiters (2017)", url: "https://stripe.com/blog/rate-limiters" }
  - { title: "Cloudflare blog, How we built rate limiting capable of scaling to millions of domains (2017)", url: "https://blog.cloudflare.com/counting-things-a-lot-of-different-things/" }
  - { title: "RFC 6585, Additional HTTP status codes (429 Too Many Requests)", url: "https://www.rfc-editor.org/rfc/rfc6585" }
  - { title: "IETF HTTPAPI working group, RateLimit header fields for HTTP (Internet-Draft)", url: "https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/" }
  - { title: "Redis docs, INCR (the rate limiter pattern)", url: "https://redis.io/docs/latest/commands/incr/" }
  - { title: "SMS prices, traffic and attack figures for Thali are planning assumptions for a made-up app, not quotes or measurements" }
lastVerified: 2026-12-14
---

## Before you start

You need last lesson's load balancer and week 1's numbers chapter. This lesson finishes layer 2. The load balancer decides **which** server gets a request; the gateway decides **whether** the request should be served at all, and attaches what every service behind it needs. You will build a rate limiter as code in LLD week 5 and design one end to end in this week's timed design; this lesson gives you the ideas both rely on.

## The situation: two bad nights at Thali

**Monday.** Thali logs customers in with a one-time password sent by SMS. Each SMS costs Thali about 20 paise. At 2 am the SMS bill for the hour is 40 times normal: a script is calling `POST /otp` for thousands of phone numbers, and some numbers get a hundred texts each ("SMS bombing"). Thali pays for every one.

**Wednesday.** Dinner is slow. The busiest endpoint is `GET /restaurants?pincode=...`, at 2,000 requests a second from a small set of addresses: a competitor's scraper copying every menu and price.

:::think
Before reading on: write the rule you would want for each night, in plain words ("no more than ... per ... per ..."). What exactly would you count, and per what?
:::

## The obvious fix, and why it hurts

The first fix most teams write is a counter inside each API server: "if this IP made more than 100 requests this minute, reject". It has three problems:

- **Wrong place.** Every service (orders, menus, login) must copy the same code, and each copy drifts.
- **Wrong count.** Thali runs 13 API servers behind a least-busy balancer. Each server sees only its share, so "100 a minute" really means "up to 1,300 a minute, depending on how the balancer spread them".
- **Wrong key.** Mobile carriers in India put many customers behind one public IP address (carrier-grade NAT). A tight per-IP limit at dinner blocks hundreds of real customers who happen to share an address, while the scraper simply rents more addresses.

## The idea, part 1: a front door

An **API gateway** is a layer 7 proxy that every external request passes before reaching any service. It does the jobs that are the same for every endpoint, once:

- **Authenticate**: check the login token, and pass the customer id on to services in a header.
- **Limit**: rate limits and request size limits.
- **Route**: `/orders` to the order service, `/menus` to the menu service, and old API versions to old code.
- **Observe**: give each request an id that every service logs, so one order can be traced end to end.

A real-world picture: the security desk in an office lobby. It checks badges, turns away crowds and points visitors to the right floor. It does not do anyone's job on the floors above.

It is often the same software as the load balancer (Envoy, NGINX, Kong) or a managed cloud service. The one rule: **no business logic in the gateway**. "Customers with an unpaid order cannot order again" belongs in the order service; put it in the gateway and every change to the rule becomes a risky change to the front door.

## The idea, part 2: rate limiting

A **rate limit** says "at most N requests per time period, per key". Three decisions make one: the **key** (who is being counted), the **algorithm** (how), and **what happens at the limit**.

### Algorithm 1: fixed window

Count requests per key per calendar minute (`otp:9876500001:14:05`), and reject once the count passes the limit. It is one counter per key per minute: cheap and easy. Its flaw is at the window edge:

```python
def fixed_window_allowed(times_s: list[float], limit: int, window_s: int = 60) -> int:
    counts: dict[int, int] = {}
    allowed = 0
    for t in times_s:
        w = int(t // window_s)
        if counts.get(w, 0) < limit:
            counts[w] = counts.get(w, 0) + 1
            allowed += 1
    return allowed

# Limit 100 a minute. A script sends 100 requests at 0:59 and 100 more at 1:00.
burst = [59.5] * 100 + [60.5] * 100
assert fixed_window_allowed(burst, limit=100) == 200      # 200 in one second, all allowed
```

Two hundred requests in one second pass a "100 a minute" limit, because they straddle two windows.

### Algorithm 2: sliding window

Count requests in the **last** 60 seconds, not in the current calendar minute. Keeping every timestamp (a sliding **log**) is exact but stores one entry per request. The common trick, used by Cloudflare among others, is the sliding window **counter**: keep this minute's and last minute's counts, and weight last minute's by how much of it still overlaps the last 60 seconds.

```python
def sliding_estimate(prev_count: int, curr_count: int, seconds_into_window: float, window_s: int = 60) -> float:
    overlap = (window_s - seconds_into_window) / window_s
    return prev_count * overlap + curr_count

# 15 seconds into the minute, after 100 last minute and 20 so far: about 95 in the last 60 s.
assert sliding_estimate(100, 20, 15) == 95.0
# The boundary burst: at 1:00.5, last minute had 100 and this one has none -> about 99.2.
# With a limit of 100, one more request fits and the other 99 of the burst are refused.
assert sliding_estimate(100, 0, 0.5) > 99
```

Two counters per key, and the boundary burst is gone. It is an estimate (it assumes last minute's requests were spread evenly), which is fine for abuse protection.

### Algorithm 3: token bucket

Picture a bucket that holds up to **B** tokens and refills at **R** tokens a second. Each request takes one token; with no token, it is refused. **R** is the long-run rate; **B** is the burst you tolerate. This matches how real clients behave: an app opening a restaurant fires ten calls at once, then nothing for a while.

```python
class TokenBucket:
    def __init__(self, rate_per_s: float, capacity: int) -> None:
        self.rate, self.capacity = rate_per_s, capacity
        self.tokens, self.last = float(capacity), 0.0

    def allow(self, now: float) -> bool:
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True

# OTP: 3 texts at once is fine, then 1 a minute.
b = TokenBucket(rate_per_s=1 / 60, capacity=3)
assert [b.allow(0), b.allow(1), b.allow(2), b.allow(10)] == [True, True, True, False]
assert b.allow(70) is True          # one token has come back
```

Step through the Monday attack with this bucket, keyed by phone number:

```scene
otp-bucket
```

(Leaky bucket, which you may also hear about, is the token bucket's twin: requests queue and drain at a fixed rate. It smooths traffic for a downstream that needs a steady pace, but it adds waiting instead of saying no.)

### Choosing the key

| Night | Key | Limit | Why |
|---|---|---|---|
| Monday, OTP | phone number | bucket of 3, refill 1 a minute; and 10 an hour | Protects each victim's phone and Thali's SMS bill |
| Monday, OTP | IP address | 100 an hour | Slows a script that rotates numbers; generous because of shared mobile IPs |
| Wednesday, menus | customer id (logged in) | 300 a minute | Real browsing is far below this |
| Wednesday, menus | IP address, anonymous traffic | 600 a minute, then a challenge | Scrapers stay anonymous; shared IPs still get room |
| Partners | API key | per contract | The key is the customer |

Good limits use the most specific key you have (customer, then API key, then device, then IP) and stack a couple of them.

### At the limit

Answer `429 Too Many Requests` with a `Retry-After` header saying how many seconds to wait, so honest clients back off. Count limits per endpoint, because a login and a menu read are not worth the same. And log every rejection: a sudden rise is how you notice an attack.

## Counting across many gateway servers

Thali runs its gateway on 13 servers, so counts must be shared. The usual design keeps them in **Redis**, which handles hundreds of thousands of small operations a second. The bucket update must be **atomic** (read, refill, take, write as one step), or two gateway servers can both take the last token. A short Lua script run inside Redis does exactly that, at one Redis round trip, under a millisecond inside the data centre, per request.

Two things go wrong with a central counter, and the answers are worth saying in an interview:

1. **Redis is slow or down.** Then every request waits on the limiter. Decide **per endpoint** whether to **fail open** (allow the request without counting) or **fail closed** (refuse it). Menus fail open: a few minutes without limits is better than no dinner. OTP fails closed: an unprotected SMS endpoint costs real money.
2. **The hottest keys.** One Redis key per busy customer is fine; one key for "all anonymous traffic" is one hot key on one Redis node. Split it, or count it locally.

At very high rates, gateways also keep a **local** bucket per server for the coarse limits and sync to Redis every few hundred milliseconds. The limit becomes approximate (it can overshoot a little), and that is usually acceptable for abuse limits; never for something like "one free order per customer", which is business logic and belongs in a database transaction.

:::qa
? Is rate limiting the same as load shedding?
No. Rate limiting is per key: "this caller has had enough". Load shedding is about the whole system: "we are overloaded, drop the least important work first", whoever sent it. Thali needs both; shedding comes up again with circuit breakers next week.
? Why not just block the scraper's IP addresses?
Do that too, but it is a game you lose slowly: addresses are cheap to rent. Limits on logged-in customers, challenges for anonymous heavy traffic and monitoring do more than a blocklist.
? Does the limit apply before or after login?
Both, with different keys. Before login there is only the IP and device; after login use the customer id, which is the fairest and hardest to fake.
? Where should the limiter run: gateway or service?
Coarse limits (per IP, per key, per endpoint) at the gateway, so bad traffic dies early. Rules that need business data ("3 failed card attempts per order") inside the service that owns that data.
? What should the app do on a 429?
Wait for `Retry-After`, then retry with backoff and jitter, as in last week's lesson; show the customer a clear message instead of spinning.
:::

## When not to use them

Do not put a rate limiter in front of internal traffic between your own services by reflex: use timeouts, circuit breakers and capacity planning there, and keep limits for things you do not control. Do not use the gateway for business rules. And a startup with one service and a few hundred users does not need a separate gateway product: the load balancer's limits and the framework's middleware are enough until they are not.

:::exercise Write a rule for the cricket final
During the cricket final, Thali runs a "10 rupees off in the 10th over" offer: `POST /offers/claim` is opened to 2 million customers at once for 60 seconds. Each customer may claim once. The offer service can take 5,000 claims a second. Which limits go where?
--- hint
Separate "protect the system" from "the business rule". One of them is not a rate limit at all.
--- answer
- "One claim per customer" is a business rule: a unique constraint on (offer, customer) in the offer database, inside the offer service. A rate limiter would be approximate and could let a second claim through.
- Protecting the service: a gateway limit on the endpoint as a whole (a token bucket for the endpoint, about 5,000 a second with a small burst), answering 429 with a short `Retry-After` so apps retry with jitter. Or queue claims and confirm asynchronously.
- Abuse: a per-customer token bucket (say 5 requests a minute) so one script cannot take the whole endpoint budget.
:::

:::exercise Sliding window counter
Finish `SlidingCounter.allow(now)`: allow a request if the estimated count over the last `window_s` seconds (the weighted previous window plus the current window) is below `limit`, and count it if allowed. Windows start at multiples of `window_s`.
--- starter python
```python
class SlidingCounter:
    def __init__(self, limit: int, window_s: int = 60) -> None:
        self.limit, self.window_s = limit, window_s
        self.window = 0          # index of the current window
        self.curr = 0            # requests counted in it
        self.prev = 0            # requests counted in the window before

    def allow(self, now: float) -> bool:
        ...   # your code
```
--- examples
```python
def test_limit_inside_one_window():
    """The 4th request in one window is refused at a limit of 3"""
    c = SlidingCounter(limit=3)
    assert [c.allow(1), c.allow(2), c.allow(3), c.allow(4)] == [True, True, True, False]
```
--- tests
```python
def test_boundary_burst_is_refused():
    """Right after a full window, only one more request fits"""
    c = SlidingCounter(limit=3)
    for t in (58, 58.5, 59):
        assert c.allow(t)
    assert [c.allow(60.5), c.allow(60.6)] == [True, False]

def test_old_traffic_fades():
    """Late in the next window, the old window barely counts"""
    c = SlidingCounter(limit=3)
    for t in (1, 2, 3):
        c.allow(t)
    assert c.allow(110) is True

def test_two_windows_later_everything_is_forgotten():
    """After two full windows nothing old counts"""
    c = SlidingCounter(limit=2)
    c.allow(1)
    c.allow(2)
    assert c.allow(150) and c.allow(151)
```
--- answer
```python
class SlidingCounter:
    def __init__(self, limit: int, window_s: int = 60) -> None:
        self.limit, self.window_s = limit, window_s
        self.window, self.curr, self.prev = 0, 0, 0

    def allow(self, now: float) -> bool:
        w = int(now // self.window_s)
        if w != self.window:
            self.prev = self.curr if w == self.window + 1 else 0
            self.curr, self.window = 0, w
        into = now - w * self.window_s
        estimate = self.prev * (self.window_s - into) / self.window_s + self.curr
        if estimate >= self.limit:
            return False
        self.curr += 1
        return True

c = SlidingCounter(limit=3)
assert [c.allow(58), c.allow(58.5), c.allow(59), c.allow(60.5), c.allow(60.6)] == [True, True, True, True, False]
```
:::

## Your design toolbox

Added in this lesson:

- One front door for what every endpoint needs (auth, limits, routing, request ids), and no business logic in it.
- A limit is a key, an algorithm and a response: count per the most specific key you have, use a sliding window or token bucket, answer 429 with `Retry-After`.
- Shared counters must be updated atomically; decide per endpoint whether a broken limiter fails open or closed.
- Rules that must be exact ("once per customer") are business rules in a database, not rate limits.

## Interview notes

### What to say in two minutes

"All external traffic goes through an API gateway behind the load balancer. It authenticates, routes to services, assigns request ids, and enforces rate limits; no business logic. Limits are token buckets keyed by the most specific identity: customer id when logged in, API key for partners, phone number for OTP, and generous per-IP limits for anonymous traffic because of carrier NAT. Counters live in Redis and update atomically with a Lua script; menus fail open if Redis is down, OTP fails closed. Rejections return 429 with `Retry-After`, and clients back off with jitter."

### Algorithms at a glance

| Algorithm | Memory per key | Bursts | Accuracy | Use it for |
|---|---|---|---|---|
| Fixed window | 1 counter | Up to 2x at window edges | Rough | Cheap, coarse limits |
| Sliding log | 1 entry per request | Exact | Exact | Low-volume, high-value limits |
| Sliding window counter | 2 counters | Smoothed | Close estimate | General API limits |
| Token bucket | 2 numbers | Allowed up to B | Exact for rate and burst | APIs whose clients burst; most common answer |
| Leaky bucket | A queue | Smoothed into a steady flow | Exact | Feeding a downstream that needs a steady pace |

### Follow-ups interviewers ask

- **"How do you rate limit across data centres?"** Usually you don't count globally: limit per region with the limit split, and accept some overshoot; global exact counting costs a cross-region round trip per request.
- **"What if Redis fails?"** Fail open or closed per endpoint; local fallback buckets; Redis replicas.
- **"How do clients know their limits?"** `RateLimit` response headers (an IETF draft standard) with limit, remaining and reset, plus 429 and `Retry-After`.
- **"Gateway or service mesh?"** The gateway is for traffic entering from outside (north-south); a mesh handles service-to-service traffic (east-west), retries, mTLS. Many companies run both.

### The staff-level edge

- Limits are a product decision as much as a technical one: published limits for partners, tiers, and what a customer sees at the limit.
- Abuse is adaptive: pair limits with detection (unusual patterns, device signals) and challenges, and measure false positives on real customers.
- A single gateway is a shared dependency for every team: keep its configuration reviewed and tested, roll changes out gradually, and keep business logic out so it changes rarely.
