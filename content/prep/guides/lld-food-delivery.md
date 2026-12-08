---
id: lld-food-delivery
title: "LLD problem: food delivery"
track: lld
kind: problem
minutes: 90
summary: "Restaurants, menus, a cart, and an order that moves through a strict lifecycle (a state machine with allowed transitions), a Strategy that assigns a delivery partner exactly once, pricing as a Strategy, and Observers for the customer, restaurant and partner apps."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy, Observer and State" }
  - { title: "Python docs, enum", url: "https://docs.python.org/3/library/enum.html" }
  - { title: "Python docs, threading.Lock", url: "https://docs.python.org/3/library/threading.html#lock-objects" }
lastVerified: 2026-12-08
---

## The problem

Design the core of a food delivery app: customers browse restaurants, build a cart, place an order; the restaurant accepts and prepares it; a delivery partner is assigned, picks it up and delivers it. Everyone sees status updates. Try it for 75 minutes with the template, then compare.

## Step 1: requirements

- Restaurants have menus of items with prices and availability. A cart holds items from **one** restaurant only.
- An order moves through: PLACED, ACCEPTED (by the restaurant), PREPARING, READY, PICKED_UP, DELIVERED. It can be CANCELLED before pickup (by the customer before PREPARING, by the restaurant before READY). Any other jump is an error.
- When the restaurant accepts, a nearby available partner is assigned; one partner per order and one active order per partner.
- Price: item total plus a delivery fee (by distance) plus tax; promotions later.
- Status changes reach the customer, restaurant and partner apps.
- Out of scope, mentioned: payments (assume paid on placing), ratings, live map tracking, search.

## Steps 2 to 4: entities and relationships

- `Restaurant` (id, location, menu), `MenuItem` (id, name, price in paise, available).
- `Cart` (customer, restaurant, lines). `Order` (id, customer, restaurant, lines, price breakdown, status, partner, history).
- `OrderStatus` enum and a table of allowed transitions, with who may make each one.
- `DeliveryPartner` (id, location, available). `AssignmentStrategy`: picks a partner for an order. `PricingStrategy`: the price breakdown.
- `OrderListener`: told about every status change (Observer).
- `OrderService`: place, transition, assign; owns the lock for assignment.

```
OrderService --> Order* --> OrderStatus (transition table)
OrderService --> AssignmentStrategy, PricingStrategy (Strategy)
OrderService --> OrderListener* (Observer)
Cart --> Restaurant, MenuItem*
```

## Step 5: patterns and why

- **A transition table** is the State pattern in its lightest form: one dict says which status may follow which, and who may trigger it. Every change goes through one method that checks it. Bugs like "delivered before picked up" become impossible.
- **Strategy** for assignment (nearest available now; later, batching two orders, or predicted ready time) and for pricing (surge, promotions).
- **Observer** for notifications: the order service never knows about push, SMS or app sockets.
- **Assignment exactly once:** two orders must not grab the same partner, and one order must not get two. One lock around "pick an available partner and mark them busy" (a conditional update in a database).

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

## Step 7: extensions to rehearse

- **No partner available:** keep the order in a "waiting for partner" queue and retry assignment when a partner becomes free (an event from `transition`), widening the radius over time.
- **Smarter assignment:** assign when the food is nearly ready, not at accept (predict prep time); batch two orders from the same restaurant to one partner. Both are new `AssignmentStrategy` classes.
- **Many servers:** the lock becomes a conditional update: `UPDATE partners SET busy = true, order_id = ? WHERE id = ? AND busy = false`, checking one row changed; or a per-partner lease in Redis.
- **Promotions:** a `PricingStrategy` decorator that applies coupons on top of the standard price (week 4's Decorator).
- **Restaurant capacity:** a restaurant can only prepare N orders at once; placing beyond it shows a longer estimate or pauses ordering.

## Self-review against the template

- The order lifecycle is a transition table with actors, and illegal moves are tested.
- The cart enforces one restaurant and available items.
- Price breakdown is exact in paise and tested.
- Assignment chooses and marks busy under one lock; the concurrent test proves no partner is shared.
- Notifications go through listeners; the core never sends anything itself.
