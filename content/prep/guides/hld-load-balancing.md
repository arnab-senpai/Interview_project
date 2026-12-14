---
id: hld-load-balancing
title: "Load balancing, on Thali's dinner rush and one slow server"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 2, the entry: one address in front of many servers. Layer 4 and layer 7 balancers, the algorithms that pick a server (round robin, least outstanding requests, power of two choices, hashing), health checks and ejecting a sick server, draining for deploys, and why sticky sessions hurt. Learned by putting Thali's API behind a balancer and surviving one slow server at dinner."
sources:
  - { title: "NGINX docs, HTTP load balancing (methods, health checks)", url: "https://nginx.org/en/docs/http/load_balancing.html" }
  - { title: "Envoy docs, Outlier detection", url: "https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/outlier" }
  - { title: "Elastic Load Balancing docs, target group routing algorithms (round robin, least outstanding requests)", url: "https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-target-groups.html" }
  - { title: "Michael Mitzenmacher, The power of two choices in randomized load balancing (IEEE TPDS, 2001)", url: "https://www.eecs.harvard.edu/~michaelm/postscripts/tpds2001.pdf" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 1, response time percentiles" }
  - { title: "Server capacity and latency figures for Thali are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

You need chapter 2 (why one server becomes many) and last week's two lessons on Thali. This lesson starts layer 2, **the entry**: the first machine that is yours. A request has found Thali's address through DNS; now something must decide which of Thali's servers answers it.

## The situation: one server is not enough any more

Thali's API runs on one big server in Mumbai. Dinner peak is now about **6,000 API requests a second**, and the team's load tests say one server handles about **800 a second** before latency climbs. The plan is obvious: run ten copies of the API. The questions are not:

- Phones know one address, `api.thali.example`. How do ten servers share it?
- When server 4 is slow or dead, who stops sending it traffic, and how fast?
- How do you deploy a new version without cutting off the orders in flight?

:::think
Before reading on: you could put all ten servers' addresses in DNS and let phones pick one. Using last week's lesson, write down two problems with that.
:::

## The obvious fix, and why it hurts

DNS with ten addresses (round-robin DNS) does spread load, and some systems use it. But last week showed its limits: phones and resolvers cache an address for the whole TTL, so a dead server keeps receiving the traffic of everyone who cached it; you cannot see how busy each server is; and a customer whose resolver happened to pick server 4 keeps hitting server 4 for minutes. DNS is good at choosing a **region**. Inside a region you want a machine that sees every request and can change its mind per request.

## The idea: one address, many servers

A **load balancer** is a server (or a managed service) that owns the public address and forwards each connection or request to one of a pool of **backend** servers. A real-world picture: the host at a busy restaurant. Guests do not walk to a table of their choice; the host looks at which waiters are free and seats them, and stops seating at a table whose waiter has gone home.

There are two kinds, named after the network layer they read:

| | Layer 4 balancer | Layer 7 balancer |
|---|---|---|
| Sees | IP addresses and ports (TCP or UDP) | Whole HTTP requests: path, headers, cookies |
| Decides | Once per connection | Once per request |
| Can do | Very fast, cheap, any protocol | Route `/orders` and `/menus` to different pools, end TLS, retry, add headers, rate limit |
| Typical use | In front of layer 7 balancers, databases, non-HTTP traffic | In front of web and API servers |

Thali puts a layer 7 balancer in front of its API: it ends TLS, routes by path, and chooses a backend per request.

## Choosing a server

**Round robin** sends request 1 to server 1, request 2 to server 2, and so on. It is fair when every request costs the same and every server is equally fast. Neither is true at Thali: a "place order" call does ten times the work of a "get restaurant" call, and one server can be slower than the others for reasons nobody planned (a noisy neighbour on the same host, a long garbage-collection pause, a cold cache after a restart).

**Least outstanding requests** (also called least connections) sends each request to the server with the fewest requests in progress. A slow server builds up in-progress requests, so it automatically gets fewer new ones. This is the default to reach for when request costs vary.

**Power of two choices**: when there are many balancers and each has only a rough view of server load, pick **two** servers at random and send to the less busy one. It sounds too simple to matter, but it removes most of the imbalance of picking one at random, and it needs no global view.

**Hashing** (by user id, or by order id) sends the same key to the same server every time. Use it only when a server keeps something useful per key, such as a local cache; later in the course, consistent hashing makes this survive servers coming and going.

Prove the difference with one slow server. Ten servers, one of them five times slower:

```python
import random

def p99_ms(choose, requests: int = 20_000, seed: int = 3) -> float:
    """Requests arrive every 1.5 ms (about 670 a second) at 10 servers; server 0 is 5x slower."""
    rnd = random.Random(seed)
    service_ms = [10.0] * 10
    service_ms[0] = 50.0
    busy_until = [0.0] * 10                  # when each server finishes its queue
    in_flight = [[] for _ in range(10)]      # finish times of requests still running
    latencies = []
    now = 0.0
    for i in range(requests):
        now += 1.5
        for s in range(10):
            in_flight[s] = [t for t in in_flight[s] if t > now]
        s = choose(i, in_flight, rnd)
        start = max(now, busy_until[s])
        busy_until[s] = start + service_ms[s] * rnd.uniform(0.8, 1.2)
        in_flight[s].append(busy_until[s])
        latencies.append(busy_until[s] - now)
    latencies.sort()
    return latencies[int(len(latencies) * 0.99)]

round_robin = lambda i, q, rnd: i % 10
least_outstanding = lambda i, q, rnd: min(range(10), key=lambda s: len(q[s]))
two_choices = lambda i, q, rnd: min(rnd.sample(range(10), 2), key=lambda s: len(q[s]))

rr, lor, p2c = p99_ms(round_robin), p99_ms(least_outstanding), p99_ms(two_choices)
assert rr > 1_000          # the slow server's queue grows without end: tens of seconds at p99
assert lor < 100           # it gets fewer requests and its queue stays short
assert p2c < 200           # two random picks get most of the way there
```

Round robin keeps feeding the slow server a tenth of all traffic, about 67 requests a second, while it can serve only 20. Its queue grows for the whole rush, and one customer in ten waits longer and longer: tens of seconds by the end. That is what the 99th percentile shows. Least outstanding requests notices the queue and routes around it.

## Health checks: noticing that a server is sick

A balancer must also stop sending traffic to a server that is down. Two ways, and good setups use both:

- **Active checks**: every few seconds the balancer calls `GET /healthz` on each server. After, say, 3 failures in a row the server is marked unhealthy and removed; after 2 successes it comes back.
- **Passive checks (outlier detection)**: the balancer watches real traffic. A server that returns, say, 5 errors in a row, or is much slower than its peers, is **ejected** for 30 seconds, then tried again.

Step through the dinner rush on four servers when server 2 starts failing:

```scene
lb-eject
```

Notice the trap in that scene. A broken server that fails **fast** has an empty queue, so a balancer choosing by load sends it **more** traffic, not less. This "black hole" is why passive checks must count errors, not only slowness.

A health check that only answers "the process is running" misses the most common real failure: the server is up but cannot reach its database. A useful `/healthz` checks the things the server cannot work without, and nothing else (if it checks a dependency that every server shares, one database blip marks the **whole pool** unhealthy, and the balancer has nowhere to send anyone).

## Deploys: draining

To deploy, you replace servers one by one. Pulling a server out abruptly cuts off its requests in flight, including someone's half-placed order. **Connection draining** fixes it: the balancer stops sending **new** requests to the server, waits for the ones in progress to finish (up to a timeout, often 30 to 300 seconds), and only then is the server stopped. For the long-lived SSE and WebSocket connections from last week, draining ends with the server closing them, so clients reconnect (with jitter) to the other servers.

## The change request that breaks sticky sessions

An early Thali engineer stored each customer's cart **in the API server's memory**, so the balancer was configured with **sticky sessions**: a cookie pins each customer to one server. Product now asks for autoscaling: add servers during dinner, remove them at 11 pm.

:::think
What happens to the carts of customers pinned to a server that autoscaling removes at 11 pm? And when a new server is added at 7 pm, which customers does it get?
:::

Removing a server loses its carts. A new server receives only new customers, so the busy servers stay busy. Sticky sessions turn every server into a unique, unreplaceable thing. The fix is to make the API servers **stateless**: keep the cart in a shared store (Redis, or the database) keyed by customer, so any server can serve any request. Then the balancer is free to send each request anywhere, and servers become interchangeable. Keep stickiness for the rare case where it is a performance optimisation, never a correctness requirement.

## Who balances the balancer?

A single balancer is a single point of failure. Managed cloud balancers run as many machines behind the scenes. Self-run balancers come in at least a pair, sharing a floating address that moves to the standby if the active one dies, or several balancers behind DNS or anycast, which you met last week. Each layer is spread by the layer in front of it: DNS chooses the region, anycast or DNS chooses the balancer, the balancer chooses the server.

:::qa
? Is a reverse proxy the same thing as a load balancer?
A reverse proxy sits in front of servers and forwards requests to them; a load balancer is a reverse proxy that spreads requests over several servers. NGINX, HAProxy and Envoy are all reverse proxies that do load balancing.
? Should the load balancer retry a failed request on another server?
Only for requests that are safe to repeat, such as reads, or writes made safe with an idempotency key (week 4's lesson). Retrying a "place order" blindly can place it twice. Also cap retries, or a struggling pool gets double the traffic exactly when it can least take it.
? Where does TLS end?
Usually at the layer 7 balancer, which needs to read HTTP to route it. Traffic from the balancer to servers inside the private network is often re-encrypted anyway, which is cheap and protects against anyone inside the network.
? How many servers should I run?
Enough for peak load at a safe utilisation, plus enough spare to lose one zone. For Thali: 6,000 requests a second at 800 per server is 7.5, so 8 servers at full load; run them at about 60%, which needs about 13, spread over at least two zones.
? Does the load balancer add latency?
A little: one more hop inside the data centre, well under a millisecond for layer 4 and a little more for layer 7. It removes far more than it adds by avoiding slow and dead servers.
:::

## When not to use them

A single internal tool on one server does not need a balancer. Do not add hashing or stickiness unless a server keeps something per key that is expensive to rebuild. And do not let health checks test shared dependencies: a check that fails on every server at once turns a database hiccup into a total outage.

:::exercise Size Thali's API pool
Peak is 6,000 requests a second; one server handles 800 at its limit; you want servers at no more than 60% at peak, and you must survive losing one of two availability zones. How many servers, and how are they spread?
--- hint
First find how many servers keep you at 60%. Then ask: if one zone disappears, is what is left still enough?
--- answer
At 60%, each server takes 480 requests a second, so 6,000 / 480 = 12.5: 13 servers in normal times. If one of two zones fails, the other zone carries everything alone. Two honest answers:

- **Comfortable:** 13 servers in each zone, 26 in total. Normally each runs at about 23%; after losing a zone, the 13 left run at about 58%.
- **Cheaper:** 8 servers in each zone, 16 in total. Normally each takes 375 a second (47%); after losing a zone, 8 servers take 750 each (94%), which survives but is close to the limit, so autoscaling must add servers quickly.

An interviewer wants to hear the arithmetic and the choice, not one magic number.
:::

:::exercise Write least outstanding requests
Finish `pick`: given the number of requests in progress on each server and the set of servers that are healthy, return the index of the healthy server with the fewest requests in progress. Break ties by the lowest index. Raise `NoHealthyServer` if none is healthy.
--- starter python
```python
class NoHealthyServer(Exception):
    pass

def pick(in_progress: list[int], healthy: set[int]) -> int:
    ...   # your code
```
--- examples
```python
def test_least_busy_wins():
    """The healthy server with the fewest requests in progress wins"""
    assert pick([5, 2, 7], {0, 1, 2}) == 1
```
--- tests
```python
def test_unhealthy_server_is_skipped():
    """An unhealthy server is never picked, however idle it looks"""
    assert pick([5, 0, 7], {0, 2}) == 0

def test_ties_go_to_the_lowest_index():
    """Ties break by the lowest index"""
    assert pick([3, 1, 1], {0, 1, 2}) == 1

def test_no_healthy_server_raises():
    """With no healthy server, pick raises NoHealthyServer"""
    try:
        pick([1, 2], set())
    except NoHealthyServer:
        return
    raise AssertionError("expected NoHealthyServer")
```
--- answer
```python
class NoHealthyServer(Exception):
    pass

def pick(in_progress: list[int], healthy: set[int]) -> int:
    candidates = [s for s in range(len(in_progress)) if s in healthy]
    if not candidates:
        raise NoHealthyServer()
    return min(candidates, key=lambda s: (in_progress[s], s))

assert pick([5, 0, 7], {0, 2}) == 0
```
:::

## Your design toolbox

Added in this lesson:

- Put one address in front of many interchangeable servers; DNS picks the region, the balancer picks the server.
- When requests or servers differ, pick by load (least outstanding requests, or two random choices), not by turn.
- Remove sick servers two ways: active health checks and passive ejection on real errors; keep health checks to what the server alone needs.
- Keep servers stateless so any server can serve any request; drain before you stop one.

## Interview notes

### What to say in two minutes

"Clients hit a regional layer 7 load balancer, which ends TLS and routes by path to pools of stateless API servers spread across two zones. It picks a backend by least outstanding requests, because request costs vary, and it removes sick servers with active health checks on `/healthz` plus outlier ejection on 5xx and latency. Session state lives in Redis, not on servers, so there are no sticky sessions and autoscaling is safe. Deploys drain connections. The balancer itself is a managed, multi-zone service; DNS spreads users across regions."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| Layer 4 | Speed, any protocol, very high throughput | No per-request routing, no HTTP-aware retries or headers |
| Layer 7 | Path routing, TLS end, retries, per-request balancing | More CPU per request, must parse HTTP |
| Round robin | Simple, fair for uniform work | Overloads slow servers; bad tail latency |
| Least outstanding requests | Routes around slow servers | Needs an accurate in-flight count; one balancer's view only |
| Power of two choices | Near-best balance with little coordination | Slightly worse than a perfect global view |
| Hash by key | Locality (caches warm per key) | Hot keys overload one server; reshuffles when the pool changes |
| Sticky sessions | Easy for stateful servers | Uneven load, lost state when a server goes, fights autoscaling |

### Follow-ups interviewers ask

- **"What if the load balancer dies?"** Managed and multi-zone, or an active-standby pair with a floating IP; several balancers behind DNS or anycast.
- **"How do you deploy with zero downtime?"** Rolling replacement with draining; or blue-green behind the balancer, switching the pool.
- **"How do you handle WebSockets?"** Layer 4 or a WebSocket-aware layer 7 balancer, balance by connection count, long idle timeouts, and drain by closing connections gradually.
- **"A request to one server times out. Retry?"** Only if idempotent, with a budget (for example, retries at most 10% of requests) so retries cannot double the load.

### The staff-level edge

- Tail latency comes from the slowest server, not the average; balancing by queue length is a tail-latency tool.
- Health checks can cause outages: a check that depends on a shared database flips every server at once. Many balancers "fail open" (send to all) when every server looks unhealthy for this reason.
- Zone-aware routing: keep traffic within a zone to save latency and cross-zone cost, but spill over when a zone runs hot.
