**The task:** "Design a food delivery app. Customers order, restaurants cook, riders deliver."

It's a big one, and that's on purpose. The interviewer wants to see if you **cut it up**. Ask, and write down what you leave out:

- "Paying, ratings, maps?" **"Leave them out."**
- "Can a cart have food from two restaurants?" "No."
- "Until when can somebody cancel?" "The customer until the cooking starts, the restaurant until the food is ready."
- "How many orders does a rider carry?" "One at a time."

Three questions are left: **who may do what**, **who brings it**, and **what does it cost**. Each gets its own class, and none knows the others.

## Now the first question

Without rules, each app simply sets the status. Then the rider taps on "delivered" by mistake, and after that the customer cancels. Who gets the money now?

## Watch a letter

```replay
parcel
```

## The way of an order

| From | To | Who may do it |
| --- | --- | --- |
| placed | accepted | restaurant |
| accepted | cooking | restaurant |
| cooking | ready | restaurant |
| ready | delivered | rider |
| placed | cancelled | customer, restaurant |
| accepted | cancelled | customer, restaurant |
| cooking | cancelled | restaurant |

Whatever isn't here **can't happen**.

```task
table
```

```task
history
```
