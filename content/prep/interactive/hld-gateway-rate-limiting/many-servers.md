Until now there was one bucket in one program. Thali has **13 gateway servers**, and the load balancer sends each request to any of them.

So where does the count live?

| | Good | Bad |
| --- | --- | --- |
| Each gateway counts alone | Fast, and needs nothing else | No gateway knows what the others let through |
| One shared store, such as Redis | One count for everybody | One more thing that can break |

With a shared store there is a trap. Two gateways can **read** the same last token at the same moment, and both take it. Checking and taking must be **one step** that nothing can come between. In Redis, that is a short script.

## When the store is down

Then you have two choices, and you make them for **each endpoint**:

- **Fail open:** let the request through without counting.
- **Fail closed:** refuse it.

Neither is right everywhere. Ask what one uncounted request costs, and what one refused request costs.

Beside this text, a script asks for one number at all 13 gateways at the same moment. Later, Redis is down for five minutes at dinner. Set the three switches.
