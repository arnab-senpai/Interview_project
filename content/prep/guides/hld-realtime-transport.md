---
id: hld-realtime-transport
title: "Polling, long polling, SSE and WebSockets, on Thali's live order tracking"
track: hld
kind: chapter
format: lesson
minutes: 60
summary: "Layer 1, second half: how a server tells a phone that something changed. Short polling, long polling, server-sent events and WebSockets compared on one feature, Thali's live tracking screen; then what persistent connections cost: memory, idle timeouts, reconnect storms, and finding the server that holds a user's connection."
sources:
  - { title: "WHATWG HTML Living Standard, Server-sent events", url: "https://html.spec.whatwg.org/multipage/server-sent-events.html" }
  - { title: "RFC 6455, The WebSocket Protocol", url: "https://www.rfc-editor.org/rfc/rfc6455" }
  - { title: "RFC 9113, HTTP/2", url: "https://www.rfc-editor.org/rfc/rfc9113" }
  - { title: "MDN, Using server-sent events", url: "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events" }
  - { title: "Marc Brooker, Exponential backoff and jitter (AWS Architecture Blog, 2015)", url: "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/" }
  - { title: "Elastic Load Balancing docs, Application Load Balancer connection idle timeout", url: "https://docs.aws.amazon.com/elasticloadbalancing/latest/application/application-load-balancers.html#connection-idle-timeout" }
  - { title: "Traffic and memory figures for Thali are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-14
---

## Before you start

You need the previous lesson (DNS, CDN and what a round trip costs). This lesson stays at layer 1, the edge of the system, and answers one question: **the server knows something new; how does the phone find out?** Ordinary HTTP cannot do it on its own, because in HTTP the client always speaks first.

## The situation: "Where is my food?"

Thali has grown. Dinner peak now looks like this:

| Thali at dinner peak | Number | Where it comes from |
|---|---|---|
| Orders in progress at once | about 40,000 | 75,000 orders in the peak hour, each about 35 minutes long |
| Customers watching the tracking screen | about 40,000 | Assume one open screen per active order |
| Status changes per order | about 6 | Placed, accepted, cooking, picked up, nearby, delivered |
| Riders online | 20,000 | Each phone reports its location every 5 seconds |

The product team's change request: **the tracking screen must show each status change within a couple of seconds, and move the rider's dot on the map as the rider moves.** The rider's location reaches Thali every 5 seconds already; the hard part is pushing it on to the customer.

:::think
Before reading on: how would you build this with only the HTTP you know (the client sends a request, the server answers)? Estimate how many requests a second your idea sends at dinner peak, and how many of them carry news.
:::

## The obvious fix: ask again and again

Most first versions do **short polling**: the app calls `GET /orders/42` every 2 seconds and redraws whatever comes back. It works, it is simple, and every cache, load balancer and log tool understands it. Now do the arithmetic:

```python
watchers = 40_000
poll_every_s = 2
requests_per_s = watchers / poll_every_s
assert requests_per_s == 20_000

# What is actually new? A location update every 5 s per order, plus 6 status changes in 35 minutes.
order_minutes = 35
news_per_order_per_s = 1 / 5 + 6 / (order_minutes * 60)
news_per_s = watchers * news_per_order_per_s
assert round(news_per_s) == 8_114

wasted_share = 1 - news_per_s / requests_per_s
assert round(wasted_share, 2) == 0.59
```

Twenty thousand requests a second, and about 60% of them come back with nothing new. Every one of them wakes the phone's radio, crosses the network, passes the load balancer, authenticates, and reads the order. Worse, a status change still waits up to 2 seconds to be seen. Poll faster and the waste grows; poll slower and the screen lags. The trouble is not the code: **the client is guessing when the server has news.**

## The idea: let the server speak when it has something

All three alternatives keep a connection open so that the server can send the moment something happens. A real-world picture: instead of calling the restaurant every two minutes to ask "is it ready?", you leave your number and they call you.

### Long polling

The client sends a request, and the server **does not answer** until there is news or about 25 seconds pass. Then the client immediately sends the next request. It is still plain HTTP, so it works everywhere, and news arrives at once. The costs: one full request per message, and a gap between a response and the next request in which an event can slip by unless the client says what it last saw (`GET /orders/42/events?after=18`).

### Server-sent events (SSE)

The client sends one request with `Accept: text/event-stream`, and the server keeps the response open forever, writing small text messages into it:

```text
id: 19
event: status
data: {"status": "picked_up", "eta_min": 12}

id: 20
event: location
data: {"lat": 22.5726, "lng": 88.3639}
```

The browser's `EventSource` reconnects by itself if the connection drops, and when it does it sends a `Last-Event-ID` header with the last `id` it saw, so the server can send what was missed. SSE is one-way (server to client), text only, and is ordinary HTTP, which proxies and load balancers handle well. Over old HTTP/1.1 a browser opens at most about six connections per site, so several SSE streams in one browser can starve other requests; HTTP/2 carries many streams over one connection and removes that problem.

### WebSockets

The client sends an HTTP request asking to **upgrade** the connection; after that it is no longer HTTP but a two-way channel of small frames, in either direction, at any time. It is the right tool when both sides talk often: chat, multiplayer, or a rider app that sends its location and receives order offers. The costs: you build reconnection, resume and heartbeats yourself, and tools that understand HTTP requests (caches, many logs, some proxies) see one long opaque connection.

### Thali's choice

| Who | Direction | Choice | Why |
|---|---|---|---|
| Customer tracking screen | Server to phone, a few messages a minute | SSE | One-way, auto-reconnect with resume built in, plain HTTP |
| Rider app | Both ways, every few seconds | WebSocket | Sends location, receives offers and must answer them quickly |
| Restaurant tablet | Server to tablet, then a tap to accept | SSE for new orders, a normal `POST` to accept | The reply is a single request; no need for a two-way channel |

Step through one tracking screen, including the moment the customer walks into a lift:

```scene
sse-resume
```

## Prove it: what the open connections cost

Holding 40,000 customers and 20,000 riders connected is not free, but it is less than it sounds. Count it:

```python
customers, riders = 40_000, 20_000
kb_per_connection = 30          # planning assumption: socket buffers, TLS state, a little app state
gb = (customers + riders) * kb_per_connection / 1_000_000
assert gb == 1.8                 # spread over a few servers, memory is not the limit

connections_per_server = 20_000   # a comfortable planning figure for an event-loop server
servers = -(-(customers + riders) // connections_per_server)
assert servers == 3               # plus spares, so that losing one is survivable
```

The bigger costs are elsewhere:

1. **Idle timeouts.** Load balancers and proxies close connections that stay silent too long (60 seconds is a common default). A tracking screen with no news for a minute gets cut. The fix: a small heartbeat every 15 to 30 seconds (an SSE comment line, or a WebSocket ping).
2. **Finding the right server.** The order service learns "order 42 was picked up", but the customer's connection lives on tracking server 3, not on whichever server handled the order. Each tracking server needs to receive the events of the orders its clients watch: it subscribes to a channel per order in a message broker (Redis pub/sub is a common first choice), and the order service publishes there. That broker is layer 6, a few weeks away; for now remember that **a push system needs a way to route a message to the server holding the connection.**
3. **Reconnect storms.** When a tracking server restarts for a deploy, its 20,000 clients all lose their connection at the same instant. If they all retry after exactly 3 seconds, the other servers take 20,000 handshakes in one second.

```python
import random

def reconnects_in_busiest_second(clients: int, base_s: float, jitter_s: float, seed: int = 7) -> int:
    rnd = random.Random(seed)
    per_second: dict[int, int] = {}
    for _ in range(clients):
        at = base_s + rnd.uniform(0, jitter_s)
        per_second[int(at)] = per_second.get(int(at), 0) + 1
    return max(per_second.values())

assert reconnects_in_busiest_second(20_000, base_s=3, jitter_s=0) == 20_000
assert reconnects_in_busiest_second(20_000, base_s=3, jitter_s=30) < 1_000
```

Adding a random delay (**jitter**) spreads the same 20,000 reconnects over half a minute: under a thousand a second instead of all at once. Grow the delay on repeated failures (**exponential backoff**) so that clients back off further when the servers are really struggling. Deploys can help too: drain a server slowly, closing its connections a few hundred at a time.

:::qa
? Is polling always wrong?
No. If updates are rare and a delay of a minute is fine (an admin dashboard, a "your refund is processed" badge), polling every 30 to 60 seconds is simple and cheap. It becomes wrong when you need fast updates for many clients.
? Why not use WebSockets for everything?
You can, but you give up what HTTP gives you for free: automatic reconnect and resume in the browser, simple load balancing, caching, standard logs. Use WebSockets when the client must also send often on the same channel.
? Do mobile apps have EventSource?
Browsers have it built in. Native apps use a small SSE client library or keep using HTTP with long polling; the protocol is simple text over HTTP, so any HTTP client can read it.
? What about push notifications?
Mobile push (through Apple's and Google's services) reaches a phone even when the app is closed, but delivery is best-effort and not instant. Thali uses it for "your food is here", not for moving a dot on a map.
? Does a WebSocket connection survive a switch from Wi-Fi to mobile data?
No. The phone gets a new address and the TCP connection breaks. Every persistent-connection design needs reconnect and resume, which is why SSE's `Last-Event-ID` is worth so much.
:::

## When not to use them

Do not hold connections open for data nobody watches live: a weekly report or an order history page is a normal request. Do not build a WebSocket system when updates flow one way; SSE is less code. And if you only need a handful of internal dashboards, a 30-second poll beats a new piece of infrastructure.

:::exercise Pick a transport for four features
For each, choose short polling, long polling, SSE or WebSocket, and give one reason: a live cricket score inside the Thali app; the restaurant tablet's "new order" alarm; a support chat between customer and agent; an admin page showing yesterday's revenue.
--- hint
Ask two questions each time: how fast must news arrive, and does the client also send often?
--- answer
- Cricket score: SSE. One-way, many viewers, a few updates a minute, and resume on reconnect.
- New-order alarm: SSE, with a normal POST to accept. Server-to-tablet only, and a missed order is costly, so resume by event id matters.
- Support chat: WebSocket. Both sides type at any moment, and typing indicators are small, frequent messages in both directions.
- Yesterday's revenue: a normal request, or polling every few minutes. Nothing changes live.
:::

:::exercise Serve what was missed
Finish `missed`: given the order's event log (a list of `(id, text)` in id order) and the `Last-Event-ID` the client sent (or `None` on a first connection), return the events the client has not seen yet.
--- starter python
```python
def missed(log: list[tuple[int, str]], last_event_id: int | None) -> list[tuple[int, str]]:
    ...   # your code
```
--- examples
```python
def test_resume_after_a_drop():
    """A client that saw event 18 gets 19 and 20"""
    log = [(17, "accepted"), (18, "rider assigned"), (19, "picked up"), (20, "nearby")]
    assert missed(log, 18) == [(19, "picked up"), (20, "nearby")]
```
--- tests
```python
def test_first_connection_gets_everything():
    """With no Last-Event-ID the client gets the whole log"""
    log = [(1, "placed"), (2, "accepted")]
    assert missed(log, None) == log

def test_up_to_date_client_gets_nothing():
    """A client that saw the last event gets an empty list"""
    log = [(1, "placed"), (2, "accepted")]
    assert missed(log, 2) == []

def test_unknown_old_id_still_works():
    """An id older than the log's start returns the whole log"""
    log = [(10, "cooking"), (11, "picked up")]
    assert missed(log, 3) == log
```
--- answer
```python
def missed(log: list[tuple[int, str]], last_event_id: int | None) -> list[tuple[int, str]]:
    if last_event_id is None:
        return list(log)
    return [(i, text) for i, text in log if i > last_event_id]

assert missed([(17, "accepted"), (18, "rider assigned"), (19, "picked up")], 18) == [(19, "picked up")]
```
:::

:::exercise Size the tracking fleet for the cricket final
During a cricket final, Thali expects 150,000 customers watching tracking screens and 50,000 riders online. Use 30 KB per connection and 20,000 connections per server. How many tracking servers do you need, with enough spare that losing one server is fine? How much memory do the connections use in total?
--- answer
200,000 connections at 20,000 per server is 10 servers; add at least one spare, and in practice about 20% headroom, so 12. Memory: 200,000 x 30 KB = 6 GB across the fleet, about 0.5 GB per server, so memory is still not the limit; file descriptors, CPU for TLS and the reconnect storm when a server dies are. When one server dies, its 20,000 clients reconnect to the other 11, so jittered backoff matters more than the spare memory.
:::

## Your design toolbox

Added in this lesson:

- If the client is guessing when the server has news, stop polling and let the server send.
- Choose by direction: one-way server push is SSE; frequent talk both ways is a WebSocket; rare updates can stay a poll.
- Every live connection breaks sometimes: give each event an id and resume from the last id the client saw.
- Persistent connections need heartbeats against idle timeouts, jittered backoff against reconnect storms, and a broker to route each message to the server holding the connection.

## Interview notes

### What to say in two minutes

"Updates flow server to client, a few per minute per order, so I'd use server-sent events for the tracking screen: plain HTTP, automatic reconnect, and resume via `Last-Event-ID` against a per-order event log. The rider app talks both ways at high frequency, so it gets a WebSocket. Tracking servers are stateful only in their connections; each subscribes to per-order channels in a pub/sub broker, and the order service publishes status changes there. I'd add a heartbeat under the load balancer's idle timeout, and clients reconnect with exponential backoff and jitter so a deploy doesn't cause a thundering herd."

### Trade-offs to name

| Option | Latency | Server cost | Direction | Watch out for |
|---|---|---|---|---|
| Short polling | Up to the interval | A full request per poll, mostly empty | Client asks | Waste grows with clients and with speed |
| Long polling | Immediate | A full request per message, held open | Server to client | Missed events between requests; needs a cursor |
| SSE | Immediate | One open connection per client | Server to client | HTTP/1.1 connection limit per site; text only |
| WebSocket | Immediate | One open connection per client | Both ways | You build reconnect, resume, heartbeats; harder to observe |

### Follow-ups interviewers ask

- **"How does a message reach the right server?"** A pub/sub layer keyed by user or order; or a connection registry (user to server) in a fast store, with servers addressed directly. Mention that the first is simpler.
- **"What if a client misses messages while disconnected?"** Event ids plus a short per-entity log (minutes of history), with a full refresh if the client is too far behind.
- **"How many connections per server?"** Tens of thousands is normal for an event-loop server; give your assumption and say what really limits it (file descriptors, TLS CPU, reconnect bursts).
- **"How do you deploy without dropping everyone?"** Drain connections gradually, jittered client backoff, and keep servers stateless apart from the connections.

### The staff-level edge

- Fan-out is the real cost in group features: one message to a group chat with 500 members is 500 sends. Design the routing layer for the fan-out, not for the number of connections.
- Ordering: if one client gets messages from several servers (after a reconnect), you need ids that order them per entity.
- Backpressure: a slow client must not let its outgoing buffer grow without bound; drop location updates (only the latest matters) but never status changes.
