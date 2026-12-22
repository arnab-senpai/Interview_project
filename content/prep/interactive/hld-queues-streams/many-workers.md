At dinner, 210 orders come in every second, and each of them changes six times: accepted, cooking, on the way and so on. That's about **1,260 events a second**. One worker manages 150.

So you need more workers, and the log is cut into **partitions**: several smaller logs side by side. Two rules come with that:

- Each partition is read by **one** worker only. A worker may have several partitions, but more workers than partitions are idle.
- Within a partition, everything stays in order. **Between** partitions there's no order at all.

And that's dangerous: if "cooking" is in one partition and "delivered" in another, then Asha may read "delivered" first, and "cooking" after that.

Which partition an event goes to is decided by its **key**. The same key always goes to the same partition.

Remember the famous chef: a fifth of all orders for one restaurant.

- No order may go backwards.
- At the end of dinner, messages are at most one minute late.
- Nobody pays for workers who do nothing.
