**Friday, 8:15 p.m.** Thali takes payments through a company called PayCo. Normally that takes 0.3 seconds. Tonight, PayCo needs 30.

Two minutes later, Thali is down. **All** of Thali: no carts, no order tracking. Even people who pay cash can't order.

## The idea: the kitchen with one back door

A cook goes to the back door to take a delivery, and the van doesn't come. The cook waits. The next cook goes too. Soon all cooks stand at the back door, and nobody is cooking.

A server has "cooks" too. Thali's order service has 200 **workers**. A worker who waits for PayCo can't do anything else.

There's a simple formula for the number of busy workers, called **Little's law**:

`busy = requests per second × seconds for each`

- Everything else needs 1,500 × 0.05 = **75** workers.
- Payments on a good evening need 21 × 0.3 = **6**.
- Payments tonight need 21 × 30 = **630**.

## Your goals

Set the three switches so that the other pages survive tonight. But don't break the **normal** evenings: there, a short network hiccup hits 2 of 100 payments.
