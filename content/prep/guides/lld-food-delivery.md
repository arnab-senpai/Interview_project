---
id: lld-food-delivery
title: "LLD problem: food delivery"
track: lld
kind: problem
format: lesson
minutes: 90
summary: "The last LLD problem, grown from an order whose status anyone can set: a transition table with allowed actors (the lightest State), a partner chosen and marked busy in one step so two orders never share a rider, Strategy for assignment and pricing, a coupon Decorator, and Observers for the customer, restaurant and partner apps."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy, Observer and State" }
  - { title: "Python docs, enum", url: "https://docs.python.org/3/library/enum.html" }
  - { title: "Python docs, threading.Lock", url: "https://docs.python.org/3/library/threading.html#lock-objects" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design the core of a food delivery app. Customers browse restaurants, build a cart and place an order. The restaurant accepts and prepares it. A delivery partner is assigned, picks it up and delivers it. Everyone sees status updates."

This is the last LLD problem in the plan, and it uses almost everything: a lifecycle with strict rules (State), swappable assignment and pricing (Strategy), notifications (Observer), and a race over who gets which delivery partner (week 5). The skill being tested is keeping all of that **out of each other's way**. Give it 75 minutes with the template first.

## Step 1: requirements, as a conversation

- **You:** Can a cart mix two restaurants?
- **Interviewer:** No. One restaurant per cart.
- **You:** What are the steps an order goes through?
- **Interviewer:** Placed, accepted by the restaurant, preparing, ready, picked up, delivered.
- **You:** Who moves it at each step? Can the customer mark it delivered?
- **Interviewer:** The restaurant moves it up to ready; the partner does pickup and delivery. Nobody else.
- **You:** Cancelling?
- **Interviewer:** The customer can cancel before preparing starts; the restaurant can cancel until it's ready. Never after pickup.
- **You:** When is a partner assigned, and how many orders can a partner carry?
- **Interviewer:** When the restaurant accepts. Nearest available partner, one order at a time.
- **You:** Price?
- **Interviewer:** Items, plus a delivery fee by distance, plus 5% tax on the items. Promotions later.
- **You:** Payments, ratings, live map, search?
- **Interviewer:** Out of scope. Assume paid when placed.

Agreed, written at the top of the file:

- Menus with prices and availability. A cart holds items from one restaurant.
- Lifecycle: PLACED, ACCEPTED, PREPARING, READY, PICKED_UP, DELIVERED, with CANCELLED from the first three. Each move has allowed actors; any other move is an error.
- On accept, assign the nearest available partner: one partner per order, one order per partner.
- Price: items + delivery by distance + 5% tax, in paise.
- Customer, restaurant and partner apps hear every change. Out of scope: payments, ratings, maps, search.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| restaurant, menu item | `Restaurant`, frozen `MenuItem` | data with availability |
| cart | class `Cart` with `add` | enforces "one restaurant, available items" |
| order | class `Order` (lines, price, status, partner, history) | the thing whose life we track |
| status, "who may change it" | enum `OrderStatus` and a `TRANSITIONS` table | the lifecycle rules in one place |
| delivery partner | class `DeliveryPartner` (location, available) | changes when assigned |
| "which partner" | interface `AssignmentStrategy`, first `NearestAvailable` | will change (Strategy) |
| price | interface `PricingStrategy`, first `StandardPricing` | promotions are coming (Strategy) |
| apps that hear updates | interface `OrderListener` | Observer |
| order service | class `OrderService` (`place`, `transition`, `assign`, a lock) | the one door for every change |

## Version 1: a status field anyone can set

The first version gives `Order` a `status` string, and each app sets it:

```python
from dataclasses import dataclass

@dataclass
class OrderV1:
    status: str = "placed"
    partner: str | None = None

o1 = OrderV1()
o1.status = "delivered"                         # the partner app taps "delivered" by mistake
o1.status = "cancelled"                         # the customer cancels a delivered order: refund?
assert o1.status == "cancelled"                 # nothing stopped either move
```

Each app checks what it thinks is right before setting the field, and each app checks slightly differently. The rules of the lifecycle live in four codebases.

## Change request 1: "make illegal moves impossible"

:::think
Write the lifecycle rules down as data, not code. What is the smallest structure that says "from READY, only the partner may move to PICKED_UP"? Where would the one check that uses it live?
:::

**Write every allowed move in one table:** a dictionary from (from-status, to-status) to the set of actors who may make that move. Then **every change goes through one method**, `transition(order, to, actor)`, which looks up the pair and refuses anything not in the table. "Delivered before picked up" and "customer cancels after pickup" become impossible, not merely unlikely.

A real-world picture: an airport. You can't reach the gate without passing security, and you can't pass security without a boarding pass. Each checkpoint checks you came through the one before it, and only the right staff can let you through.

This is the State pattern in its lightest form. The ATM had a class per state because each state **did** different things (take a card, check a PIN, dispense). An order's statuses mostly just **allow different next steps**, so a table says it all in eight lines. If one status later gains real behaviour, that one can become a class.

## Change request 2: "two orders got the same rider"

On accept, the service picks the nearest available partner and marks them busy. Two restaurants accept at the same moment, slowed down:

```python
riders = {"p1": True, "p2": True}               # id -> available
first_pick = next(r for r, free in riders.items() if free)    # order A picks p1
second_pick = next(r for r, free in riders.items() if free)   # order B picks before A marks p1 busy
riders[first_pick] = False
riders[second_pick] = False
assert first_pick == second_pick == "p1"        # one rider, two orders; p2 sits idle
```

Check-then-act once more. "Choose an available partner" and "mark them busy" must be **one step**, under one lock (or, with a database, one conditional `UPDATE ... WHERE available`). The choosing rule itself (nearest, least busy, batch two orders) is a Strategy, passed in.

## Change requests 3 and 4: "notify everyone", "add coupons"

**Notifications:** the customer, restaurant and partner apps all want every change, and next month so does an SMS service. The order service announces each change to a list of listeners and knows nothing about push or SMS: week 3's **Observer**.

**Pricing:** "items + delivery + tax" today, coupons and surge pricing tomorrow. Pricing goes behind a `PricingStrategy`. A coupon applies **on top of** any pricing, so it is a wrapper around a strategy: week 4's **Decorator**. The first exercise builds it.

## Step 6: reference code

```python
from __future__ import annotations

import itertools
import math
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

class OrderStatus(Enum):
    PLACED = "placed"
    ACCEPTED = "accepted"
    PREPARING = "preparing"
    READY = "ready"
    PICKED_UP = "picked_up"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

S = OrderStatus
# (from, to) -> who may do it
TRANSITIONS: dict[tuple[OrderStatus, OrderStatus], set[str]] = {
    (S.PLACED, S.ACCEPTED): {"restaurant"},
    (S.ACCEPTED, S.PREPARING): {"restaurant"},
    (S.PREPARING, S.READY): {"restaurant"},
    (S.READY, S.PICKED_UP): {"partner"},
    (S.PICKED_UP, S.DELIVERED): {"partner"},
    (S.PLACED, S.CANCELLED): {"customer", "restaurant"},
    (S.ACCEPTED, S.CANCELLED): {"customer", "restaurant"},
    (S.PREPARING, S.CANCELLED): {"restaurant"},
}

class OrderError(Exception):
    pass

@dataclass(frozen=True)
class MenuItem:
    id: str
    name: str
    price: int                                     # paise
    available: bool = True

@dataclass
class Restaurant:
    id: str
    location: tuple[float, float]
    menu: dict[str, MenuItem]

@dataclass
class Cart:
    customer: str
    restaurant: Restaurant | None = None
    lines: dict[str, int] = field(default_factory=dict)

    def add(self, restaurant: Restaurant, item_id: str, qty: int = 1) -> None:
        if self.restaurant and self.restaurant.id != restaurant.id:
            raise OrderError("a cart holds items from one restaurant; clear it first")
        item = restaurant.menu.get(item_id)
        if item is None or not item.available:
            raise OrderError(f"{item_id} is not available")
        self.restaurant = restaurant
        self.lines[item_id] = self.lines.get(item_id, 0) + qty

@dataclass
class DeliveryPartner:
    id: str
    location: tuple[float, float]
    available: bool = True

@dataclass
class Order:
    id: str
    customer: str
    restaurant: Restaurant
    lines: dict[str, int]
    price: dict[str, int]
    status: OrderStatus = S.PLACED
    partner: DeliveryPartner | None = None
    history: list[tuple[OrderStatus, str]] = field(default_factory=list)

class PricingStrategy(Protocol):
    def price(self, restaurant: Restaurant, lines: dict[str, int], distance_km: float) -> dict[str, int]: ...

class StandardPricing:
    def price(self, restaurant: Restaurant, lines: dict[str, int], distance_km: float) -> dict[str, int]:
        items = sum(restaurant.menu[i].price * q for i, q in lines.items())
        delivery = 2_000 + 1_000 * math.ceil(max(0.0, distance_km - 2))   # Rs 20 base, Rs 10 per km after 2 km
        tax = items * 5 // 100
        return {"items": items, "delivery": delivery, "tax": tax, "total": items + delivery + tax}

class AssignmentStrategy(Protocol):
    def choose(self, order: Order, partners: list[DeliveryPartner]) -> DeliveryPartner | None: ...

def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.dist(a, b)                         # flat-grid stand-in for a road distance

class NearestAvailable:
    def __init__(self, max_km: float = 5.0) -> None:
        self.max_km = max_km

    def choose(self, order: Order, partners: list[DeliveryPartner]) -> DeliveryPartner | None:
        near = [p for p in partners if p.available and km(p.location, order.restaurant.location) <= self.max_km]
        return min(near, key=lambda p: (km(p.location, order.restaurant.location), p.id), default=None)

class OrderListener(Protocol):
    def on_status(self, order: Order, actor: str) -> None: ...

class OrderService:
    def __init__(self, partners: list[DeliveryPartner], pricing: PricingStrategy,
                 assignment: AssignmentStrategy) -> None:
        self.partners, self.pricing, self.assignment = partners, pricing, assignment
        self.orders: dict[str, Order] = {}
        self.listeners: list[OrderListener] = []
        self._ids = itertools.count(1)
        self._assign_lock = threading.Lock()

    def place(self, cart: Cart, customer_location: tuple[float, float]) -> Order:
        if not cart.lines or cart.restaurant is None:
            raise OrderError("empty cart")
        r = cart.restaurant
        price = self.pricing.price(r, cart.lines, km(r.location, customer_location))
        order = Order(f"o{next(self._ids)}", cart.customer, r, dict(cart.lines), price)
        order.history.append((S.PLACED, "customer"))
        self.orders[order.id] = order
        self._notify(order, "customer")
        return order

    def transition(self, order_id: str, to: OrderStatus, actor: str) -> Order:
        order = self.orders[order_id]
        allowed = TRANSITIONS.get((order.status, to))
        if allowed is None or actor not in allowed:
            raise OrderError(f"{actor} cannot move {order.status.value} -> {to.value}")
        order.status = to
        order.history.append((to, actor))
        if to is S.ACCEPTED:
            self.assign(order)
        if to in (S.DELIVERED, S.CANCELLED) and order.partner:
            order.partner.available = True         # free the partner
        self._notify(order, actor)
        return order

    def assign(self, order: Order) -> DeliveryPartner | None:
        with self._assign_lock:                    # choose and mark busy as one step
            if order.partner:
                return order.partner               # assigned once only
            p = self.assignment.choose(order, self.partners)
            if p:
                p.available = False
                order.partner = p
            return p

    def _notify(self, order: Order, actor: str) -> None:
        for listener in self.listeners:
            listener.on_status(order, actor)
```

## Step 6b: tests that prove the rules

```python
class Recorder:
    def __init__(self) -> None:
        self.seen: list[tuple[str, str, str]] = []
    def on_status(self, order: Order, actor: str) -> None:
        self.seen.append((order.id, order.status.value, actor))

dosa = Restaurant("r1", (0.0, 0.0), {"masala": MenuItem("masala", "Masala dosa", 12_000),
                                     "coffee": MenuItem("coffee", "Filter coffee", 4_000),
                                     "vada": MenuItem("vada", "Vada", 6_000, available=False)})
pizza = Restaurant("r2", (1.0, 1.0), {"margherita": MenuItem("margherita", "Margherita", 30_000)})

# Cart rules: one restaurant, available items only.
cart = Cart("asha")
cart.add(dosa, "masala", 2)
cart.add(dosa, "coffee")
for bad in (lambda: cart.add(pizza, "margherita"), lambda: cart.add(dosa, "vada")):
    try:
        bad()
        raise AssertionError("should refuse")
    except OrderError:
        pass

partners = [DeliveryPartner("p1", (3.0, 0.0)), DeliveryPartner("p2", (1.0, 0.0)), DeliveryPartner("p3", (9.0, 9.0))]
svc = OrderService(partners, StandardPricing(), NearestAvailable(max_km=5))
rec = Recorder()
svc.listeners.append(rec)

# Price: items 28,000; 4 km away -> 2,000 + 2 x 1,000 delivery; 5% tax on items.
o = svc.place(cart, customer_location=(4.0, 0.0))
assert o.price == {"items": 28_000, "delivery": 4_000, "tax": 1_400, "total": 33_400}

# Lifecycle with the right actors; the nearest available partner is assigned on accept.
svc.transition(o.id, S.ACCEPTED, "restaurant")
assert o.partner.id == "p2" and not partners[1].available
for step, actor in ((S.PREPARING, "restaurant"), (S.READY, "restaurant"),
                    (S.PICKED_UP, "partner"), (S.DELIVERED, "partner")):
    svc.transition(o.id, step, actor)
assert o.status is S.DELIVERED and partners[1].available     # partner freed
assert [s for _, s, _ in rec.seen] == ["placed", "accepted", "preparing", "ready", "picked_up", "delivered"]

# Illegal moves are refused: wrong order, wrong actor, cancelling after pickup.
o2 = svc.place(cart, (1.0, 0.0))
for to, actor in ((S.READY, "restaurant"), (S.ACCEPTED, "customer")):
    try:
        svc.transition(o2.id, to, actor)
        raise AssertionError("should refuse")
    except OrderError:
        pass
svc.transition(o2.id, S.CANCELLED, "customer")
assert o2.status is S.CANCELLED

# Many orders accepted at once never share a partner; extra orders wait unassigned.
orders = [svc.place(cart, (1.0, 0.0)) for _ in range(6)]
threads = [threading.Thread(target=svc.transition, args=(x.id, S.ACCEPTED, "restaurant")) for x in orders]
for t in threads: t.start()
for t in threads: t.join()
assigned = [x.partner.id for x in orders if x.partner]
assert sorted(assigned) == ["p1", "p2"]                       # p3 is too far; no partner twice
assert sum(1 for x in orders if x.partner is None) == 4
```


## Mistakes reviewers see

- **A status field anyone can set.** Put every allowed move, with its actors, in one table, and every change through one method.
- **Choosing a partner and marking them busy as two steps.** Two orders share a rider. One lock, or one conditional update.
- **Assignment logic inside `Order`.** An order can't see other orders or riders. The service decides.
- **The service sending pushes and SMS itself.** Use listeners; channels change more often than order rules.
- **Floats for money,** or tax computed on the total including delivery when the rule said items only. Paise, and the rule written down.
- **Carts that silently mix restaurants.** Refuse, and let the app ask "clear the cart?".

:::qa
? Why a transition table here, when the ATM used State classes?
Because the statuses mostly differ in **what may come next**, not in what they do. A table makes the whole lifecycle readable in one screen and easy to check in a test. If one status grows real behaviour (say, PREPARING starts a timer and pings the kitchen), give that one a class, or run a hook on entering it.
? Why assign the partner on accept rather than when the food is ready?
It is the simplest rule and the one the interviewer gave. Real apps predict prep time and assign so the partner arrives just as the food is ready. That is a new `AssignmentStrategy` plus a trigger at a different status; say so as an extension.
? What if no partner is available?
The order stays accepted with no partner, and the service retries when a partner frees up (`transition` to DELIVERED or CANCELLED is a natural moment), widening the search radius over time. The reference code leaves the order unassigned; the extensions describe the retry.
? Why keep a history list on the order?
Support staff need to see who moved the order and when ("the restaurant cancelled at 8:14"), and it is cheap. In a database it is its own table, written in the same transaction as the status change.
? How does this work with many servers?
The lock becomes a conditional update: `UPDATE partners SET available = false WHERE id = ? AND available = true`, and check one row changed. Status changes likewise update `WHERE id = ? AND status = <expected from>`, so two people can't both move an order from the same status.
:::

:::exercise Coupons on top of any pricing
A coupon gives a flat amount off the items, never more than the items' total, and tax is still on the full item price. Write `WithCoupon`, a pricing wrapper that works around any `PricingStrategy`, and use it in an `OrderService` without editing `StandardPricing`.

```python
class WithCoupon:
    def __init__(self, inner: PricingStrategy, off: int) -> None:
        ...   # your code
    def price(self, restaurant: Restaurant, lines: dict[str, int], distance_km: float) -> dict[str, int]:
        ...
```
--- hint
Call the inner strategy, then add a "coupon" line (a negative number) and lower the total by the same amount.
--- answer
```python
class WithCoupon:
    def __init__(self, inner: PricingStrategy, off: int) -> None:
        self.inner, self.off = inner, off

    def price(self, restaurant: Restaurant, lines: dict[str, int], distance_km: float) -> dict[str, int]:
        p = self.inner.price(restaurant, lines, distance_km)
        discount = min(self.off, p["items"])
        return {**p, "coupon": -discount, "total": p["total"] - discount}

promo = OrderService([DeliveryPartner("p9", (0.0, 0.0))], WithCoupon(StandardPricing(), off=5_000), NearestAvailable())
promo_cart = Cart("ravi")
promo_cart.add(dosa, "coffee")
priced = promo.place(promo_cart, customer_location=(1.0, 0.0)).price
assert priced == {"items": 4_000, "delivery": 2_000, "tax": 200, "total": 2_200, "coupon": -4_000}
```

The coupon was capped at the items' total (4,000), and `StandardPricing` didn't change.
:::

:::exercise A new domain: a parcel's journey
A courier parcel goes BOOKED, PICKED, IN_TRANSIT, OUT_FOR_DELIVERY, DELIVERED. From OUT_FOR_DELIVERY it may also go to FAILED_ATTEMPT, and from there back to OUT_FOR_DELIVERY the next day, at most twice, after which it goes to RETURNED. Write the transition table and a `Parcel.move(to)` that enforces it, including the two-attempt limit.
--- hint
The table handles which moves exist. The attempt limit is extra state on the parcel: count failed attempts, and refuse a third OUT_FOR_DELIVERY after two failures, allowing RETURNED instead.
--- answer
```python
PARCEL_MOVES = {
    ("booked", "picked"), ("picked", "in_transit"), ("in_transit", "out_for_delivery"),
    ("out_for_delivery", "delivered"), ("out_for_delivery", "failed_attempt"),
    ("failed_attempt", "out_for_delivery"), ("failed_attempt", "returned"),
}

class Parcel:
    def __init__(self) -> None:
        self.status, self.failures = "booked", 0

    def move(self, to: str) -> None:
        if (self.status, to) not in PARCEL_MOVES:
            raise OrderError(f"cannot go {self.status} -> {to}")
        if self.status == "failed_attempt" and to == "out_for_delivery" and self.failures >= 2:
            raise OrderError("two attempts failed; return it")
        if to == "failed_attempt":
            self.failures += 1
        self.status = to

parcel = Parcel()
for step in ("picked", "in_transit", "out_for_delivery", "failed_attempt",
             "out_for_delivery", "failed_attempt"):
    parcel.move(step)
try:
    parcel.move("out_for_delivery")                  # a third try is not allowed
    raise AssertionError("should refuse")
except OrderError:
    pass
parcel.move("returned")
assert parcel.status == "returned" and parcel.failures == 2
```
:::

## Interview notes

**Requirements:** menus with availability; one-restaurant cart; lifecycle PLACED to DELIVERED with CANCELLED from the first three, each move limited to certain actors; nearest available partner assigned on accept, one order each; price = items + delivery by distance + 5% tax on items, in paise; every change reaches the three apps.

**Classes:** `Restaurant`, `MenuItem`, `Cart`, `Order` (with history), `OrderStatus` + `TRANSITIONS` table, `DeliveryPartner`, `AssignmentStrategy` (`NearestAvailable`), `PricingStrategy` (`StandardPricing`), `OrderListener`, `OrderService` (place, transition, assign under a lock).

**Say out loud:** transition table as the lightest State, one method for every change; choose-and-mark-busy as one step (lock or conditional update); Strategy for assignment and pricing, Decorator for coupons; Observer for notifications; history for support.

**Extensions to rehearse:**

- **No partner available:** keep the order in a "waiting for partner" queue and retry assignment when a partner becomes free (an event from `transition`), widening the radius over time.
- **Smarter assignment:** assign when the food is nearly ready, not at accept (predict prep time); batch two orders from the same restaurant to one partner. Both are new `AssignmentStrategy` classes.
- **Many servers:** the lock becomes a conditional update: `UPDATE partners SET busy = true, order_id = ? WHERE id = ? AND busy = false`, checking one row changed; or a per-partner lease in Redis.
- **Promotions:** a `PricingStrategy` decorator that applies coupons on top of the standard price (week 4's Decorator).
- **Restaurant capacity:** a restaurant can only prepare N orders at once; placing beyond it shows a longer estimate or pauses ordering.
