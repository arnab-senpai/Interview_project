---
id: hld-reliability-observability
title: "Reliability and observability"
track: hld
kind: chapter
minutes: 60
summary: "How systems stay up when parts fail, and how you know when they do not: SLOs and error budgets, timeouts and retries with backoff and jitter, circuit breakers, load shedding, bulkheads, idempotency, graceful degradation, and the three signals (metrics, logs, traces) with the four golden signals to alert on."
sources:
  - { title: "Google, Site Reliability Engineering (O'Reilly, 2016), chapter 4: Service Level Objectives", url: "https://sre.google/sre-book/service-level-objectives/" }
  - { title: "Google, Site Reliability Engineering, chapter 6: Monitoring Distributed Systems (the four golden signals)", url: "https://sre.google/sre-book/monitoring-distributed-systems/" }
  - { title: "Google, Site Reliability Engineering, chapter 22: Addressing Cascading Failures", url: "https://sre.google/sre-book/addressing-cascading-failures/" }
  - { title: "Marc Brooker, Timeouts, retries, and backoff with jitter (Amazon Builders' Library)", url: "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/" }
  - { title: "Michael Nygard, Release It!, 2nd ed. (Pragmatic Bookshelf, 2018), stability patterns" }
lastVerified: 2026-12-08
---

## Why this comes up

Every design round ends at "what happens when X fails?" and "how would you know?". The interviewer wants specifics: a number for the target, a timeout with a value, a retry policy that does not make the outage worse, and the alert that wakes someone up. This is layer 7 of the request path: the parts that wrap everything else.

## Start with a target: SLIs, SLOs and error budgets

- **SLI** (indicator): a measured ratio. "Share of feed requests that return 2xx within 300 ms."
- **SLO** (objective): the target for it over a window. "99.9% over 28 days."
- **Error budget:** what the SLO allows to fail. 99.9% of 28 days is about 40 minutes of full outage, or 0.1% of requests.

| Availability | Downtime a 30-day month | Downtime a year |
|---|---|---|
| 99% | 7.2 hours | 3.65 days |
| 99.9% | 43 minutes | 8.8 hours |
| 99.99% | 4.3 minutes | 53 minutes |

Why it matters in a design: the SLO decides how much redundancy you pay for. Two independent replicas each 99.9% available give about 99.9999% together if failover is instant, but serial dependencies multiply the other way: a request that needs three 99.9% services in a row is at best 99.7%.

```python
def serial(*availabilities: float) -> float:
    """A request that needs every one of these to work."""
    out = 1.0
    for a in availabilities:
        out *= a
    return out

def parallel(a: float, copies: int) -> float:
    """Any one of several independent copies is enough."""
    return 1 - (1 - a) ** copies

assert round(serial(0.999, 0.999, 0.999), 4) == 0.997
assert round(parallel(0.999, 2), 6) == 0.999999
budget_minutes = (1 - 0.999) * 28 * 24 * 60
assert 40 < budget_minutes < 41
```

## Timeouts: every remote call gets one

- Without a timeout, a slow dependency holds your threads until you run out of them, and its outage becomes yours.
- Set it from the dependency's latency: a little above its p99 (say p99 of 80 ms, timeout 150 ms), not a round "30 seconds".
- Propagate a **deadline** down the call chain: if the caller gives up at 500 ms, a service three hops down should not keep working at 600 ms.

## Retries: with backoff, jitter and a budget

Retries fix brief, random failures and make big outages worse. The rules:

- Only retry what is safe to repeat: reads, and writes made idempotent (below). Never blindly retry a payment.
- **Exponential backoff with jitter:** wait base x 2^attempt, capped, and pick a random time up to that. Without jitter, every client that failed together retries together, in waves.
- **Cap attempts** (2 or 3) and keep a **retry budget** (retries no more than about 10% of requests). Retrying at every layer multiplies: 3 tries at each of 3 layers is 27 calls to the bottom service.

```python
import random

def backoff_delays(attempts: int, base_ms: float = 50, cap_ms: float = 2_000, rng=random.Random(1)) -> list[float]:
    """'Full jitter': a random wait between 0 and the exponential ceiling."""
    return [rng.uniform(0, min(cap_ms, base_ms * 2 ** i)) for i in range(attempts)]

delays = backoff_delays(6)
assert all(0 <= d <= min(2_000, 50 * 2 ** i) for i, d in enumerate(delays))
assert len(set(round(d) for d in delays)) > 1      # clients spread out instead of retrying in step

def calls_to_bottom(tries_per_layer: int, layers: int) -> int:
    return tries_per_layer ** layers

assert calls_to_bottom(3, 3) == 27                 # why only one layer should retry
```

## Circuit breakers: stop calling what is down

After too many failures in a window, a breaker **opens**: calls fail fast without touching the dependency, which gets room to recover. After a cool-down it goes **half-open** and lets a few trial calls through; success closes it, failure opens it again. Pair it with a fallback (cached data, a default, a degraded page).

```python
class CircuitBreaker:
    def __init__(self, failure_threshold: int, cooldown_s: float, clock) -> None:
        self.threshold, self.cooldown, self.clock = failure_threshold, cooldown_s, clock
        self.failures, self.state, self.opened_at = 0, "closed", 0.0

    def call(self, fn, fallback):
        if self.state == "open":
            if self.clock() - self.opened_at < self.cooldown:
                return fallback()                  # fail fast, no call
            self.state = "half-open"               # let one trial through
        try:
            result = fn()
        except Exception:
            self.failures += 1
            if self.state == "half-open" or self.failures >= self.threshold:
                self.state, self.opened_at = "open", self.clock()
            return fallback()
        self.failures, self.state = 0, "closed"
        return result

now = [0.0]
calls = []
def flaky():
    calls.append(now[0])
    raise TimeoutError
cb = CircuitBreaker(failure_threshold=3, cooldown_s=10, clock=lambda: now[0])
for _ in range(5):
    assert cb.call(flaky, lambda: "cached") == "cached"
assert len(calls) == 3 and cb.state == "open"      # the last two never reached the dependency
now[0] = 11
assert cb.call(lambda: "fresh", lambda: "cached") == "fresh" and cb.state == "closed"
```

## Protecting yourself under load

- **Load shedding:** when queues grow past a limit, reject new work early with 503 (cheap) rather than accept it and time out later (expensive). Shed low-priority traffic first.
- **Bulkheads:** separate thread pools or connection pools per dependency or per customer tier, so one slow dependency cannot use up every thread.
- **Rate limiting** (week 4's design) at the edge, per client.
- **Bounded queues** everywhere: an unbounded queue just turns overload into memory exhaustion and huge latency.

## Correct under retries: idempotency

A client times out, retries, and the first request had actually succeeded. Without protection, the order is placed twice. The fix: the client sends an **idempotency key** (a UUID per logical operation); the server stores key -> result for a day and returns the stored result for a repeat. Week 7's outbox chapter handles the same problem between services.

## Graceful degradation

Decide in advance what to drop when a dependency is down: the feed without "people you may know", the product page without recommendations, search results from a slightly stale index. Serving something useful beats an error page. Name the fallback for each dependency in your design.

## Observability: knowing what is happening

- **Metrics:** cheap numbers over time, for dashboards and alerts. Aggregated, so they cannot tell you which request failed.
- **Logs:** a structured record per event (JSON with request id, user id, latency). Rich, expensive at volume; sample the boring ones.
- **Traces:** one request's path across services with timing per hop, joined by a trace id passed in headers (OpenTelemetry). The tool for "which service made this slow".

**The four golden signals** to monitor per service: **latency** (p50, p99, and of failed requests separately), **traffic** (requests a second), **errors** (rate of failures, including wrong answers), **saturation** (how full: CPU, memory, queue depth, connection pool).

**Alert on symptoms users feel, not causes:** page someone when the error budget is burning fast (for example, at a rate that would spend a month's budget in a few hours), not when one machine's CPU is high. Causes go on dashboards for diagnosis.

## How to use this in a design round

- State the SLO with a number, and which path it covers.
- For each external call on the hot path: timeout value, retry policy (or "no retry, not idempotent"), breaker and fallback.
- Name where you shed load and what you degrade first.
- Name the dashboards (golden signals per service) and the one or two alerts that page.

## Check yourself

- A request goes through 4 services in a row, each 99.95% available. What is the best possible availability of the request?
- Why does retrying at every layer of a call chain turn a small slowdown into an outage?
- What does a circuit breaker do in the half-open state, and why not close it straight away?
- Which golden signal would first show that a database connection pool is too small?
