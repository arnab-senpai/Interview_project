A customer taps **Place order**. Before Thali answers, it does all of this:

| Step | Time |
|---|---|
| save the order | 40 ms |
| tell the restaurant | 120 ms |
| message to the customer's phone | 150 ms |
| receipt by SMS | 400 ms |
| loyalty points | 60 ms |
| numbers for the analysts | 80 ms |

That's 850 ms on a good day. And today the SMS company is down. So checkout reports an error, the customer believes that nothing was ordered, and the restaurant is already cooking.

## The idea: the slip on the spike

In a small restaurant the waiter doesn't stand beside the cook until the food is ready. They write a slip, put it on a **spike**, and go back to the guests. The cooks take slips when they have time. If a cook goes home sick, the slip is still there.

A **broker** is such a spike for programs: Kafka, SQS, RabbitMQ. One program puts a message in. Others take it out, later, at their own speed.

## Your goals

- The customer has an answer within 100 ms.
- The SMS company may be down, and people can still order.
- When a server restarts, no work is lost. Thali restarts servers with every new version, several times a day.
