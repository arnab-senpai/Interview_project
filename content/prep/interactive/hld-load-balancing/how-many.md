"Ten servers" was a guess. In an interview you're expected to **calculate** it.

What you know:

- At the peak there are 6,000 requests a second.
- One server can do 800. At that point it's at 100%, and everything gets slow. So plan for less.
- Servers stand in different buildings, called **availability zones**. A whole building can lose its power.

So the question isn't "how many do I need?" It's "how many do I need **when a building is gone**?"

There's a second decision hidden here. If a server remembers something about its customers, you can't take it away. Look at what happens at 11 p.m., when half of the servers are switched off.
