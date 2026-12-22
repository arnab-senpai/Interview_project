**Four places, four jobs.** `Inventory` knows what is on the shelf. `Customer` knows orders and credit. A `PaymentMethod` knows how one way of paying works. `Shop` only connects them.

**Credit is worked out, not stored.** `credit_left` adds up the unpaid orders each time. So there is no second number to forget when an order is paid. With thousands of orders per customer you would store it, and then you must update both in one place.

**DELAYED is worked out too.** Nothing runs at midnight. The status is a question about a date, so `status(on)` answers it.

**Stock first, payment second.** `buy` takes the stock before it waits for the payment, and gives it back if the payment fails. The other order looks natural (check, pay, then take), but a second buyer can pass the check while the first is still paying.

**The surprise cost two places.** The rule lives in `Customer.is_blocked`, and `PayLater` asks it. `buy` did not change.

**What this leaves out.** With real threads, `take` needs a lock around its check and its change. Hold the lock for those lines only, never during `charge`.
