"Is your system reliable?" Everybody says yes. A better question is: **how many minutes a month may it be down?**

| Promise | May be down in a month |
| --- | --- |
| 99% | 7 hours |
| 99.9% | 43 minutes |
| 99.99% | 4 minutes |

Thali promises itself **99.9%** for orders. The 43 minutes are called the **error budget**. It's there to be used, for example for new versions. But when it's gone, it's gone.

## The idea: a chain and a rope

A **chain** holds only if every link holds. Each further link makes it weaker. That's how it is with services that are all needed for one order.

In a **rope**, many threads carry the same load. One may tear. That's how it is with several servers for the same job.

So there are two ways to get better: more threads, or **fewer links**.

## Now decide

For one order, five things have to work: the gateway, the orders, the menu, the tips ("goes well with this") and the payment. Until now, all of them are links of the chain.
