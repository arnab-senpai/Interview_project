A taxi company in Pune needs a small trip desk.

- The fare depends on the day. `NormalFare` is 30 rupees plus 12 a km. `RainFare` is the normal fare times 2. There will be more kinds of fare.
- `TripDesk(fare)` holds the fare in use. It can be changed at any time with `desk.fare = ...`
- `desk.finish(km)` returns what the trip costs, and tells everyone who subscribed with `desk.subscribe(listener)`.
- A listener has a method `on_trip(km, rupees)`. If one listener fails, the others are still told and `finish` still returns the cost.

Each fare has a method `price(km)`. `TripDesk` should make no decision about fares itself.
