Every evening, Thali gets about 6,000 requests a second. One server can do about 800. So there are now ten of them, and somebody has to decide who gets the next request.

That's the job of a **load balancer**. It has the public address, and it passes each request on to one of the servers.

## The idea: the host in a restaurant

Guests don't look for a waiter by themselves. The host at the door does it. A bad host sends guests to the waiters in turns, even if one of them has ten angry tables. A good host **looks** who is free. And they notice when a waiter has gone home.

## Two bad evenings

You choose two things: how the host picks, and how they notice that somebody is ill. Then three things happen:

1. One of the ten servers is **five times slower** than the others. How long do the unlucky customers wait? We look at the slowest 1 in 100.
2. One server has a wrong password after an update. It's running, but it answers every request with an error, and does it **very fast**.
3. The shared database has a problem for ten seconds. The menu pages come from a cache and don't need it.

Beside this text, a small model replays about 670 requests a second. Change one switch at a time.
