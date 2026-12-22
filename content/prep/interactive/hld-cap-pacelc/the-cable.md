Thali now has servers in two cities. All data is in **Mumbai**. In **Kolkata**, there's a copy that is usually half a second behind.

- From Kolkata to the copy nearby: **12 ms**.
- From Kolkata to Mumbai: **60 ms**.

At 8 p.m. a digger cuts the cable between the two. Both cities are running, and both have customers. They just **can't talk to each other**. That's called a partition.

## The idea: two shop assistants without a telephone

Two shops belong together, and the telephone is dead. Somebody comes in with a voucher that's valid only once. The assistant can do one of two things:

- **"Sorry, I can't check that now."** The voucher is safe, and the customer is annoyed.
- **"All right."** The customer is happy, and perhaps the same voucher has just been used in the other shop.

There is no third way. That's all that the famous **CAP theorem** says: while the line is cut, you can be **right** or you can **answer**, but not both.

What it does **not** say: that you have to decide once, for the whole shop. If somebody only asks about the opening hours, the assistant can happily answer.

## Now decide

These are the numbers for customers in Kolkata, with one cut of an hour. "Turned away" is about the time of the cut.
