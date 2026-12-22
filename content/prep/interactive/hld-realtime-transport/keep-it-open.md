40,000 customers and 20,000 riders are connected. That's **60,000 open lines**. Memory isn't the problem: at about 30 KB each, they need less than 2 GB in all.

Two other things go wrong.

**Silence.** Between the phone and your server there's a load balancer. If a line is quiet for too long, often 60 seconds, it's closed. So the server sends a tiny empty message now and then, a **heartbeat**.

**A server that dies.** Its customers all connect again, to the servers that are left. Can those take them? As a planning figure, one server holds about 20,000 lines.

Set both switches.
