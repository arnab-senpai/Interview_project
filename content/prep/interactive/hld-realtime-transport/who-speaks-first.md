You've ordered dinner and you look at the map every ten seconds. Where's my food?

Thali knows. The rider's phone reports its position every 5 seconds. But how does the news reach **your** phone? In normal HTTP the phone always speaks first, and the server can only answer.

The simplest way is to ask, and ask again: "Anything new? Anything new?" It's called **polling**.

## The idea: leave your number

You don't call the restaurant every two minutes to ask whether your table is free. You leave your number, and **they call you**.

There are three ways to do that, and all of them keep a line open:

- **Long polling:** the phone asks, and the server waits with its answer until there's news. Then the phone asks again.
- **SSE:** the phone asks once. The answer never ends, and the server writes each piece of news into it.
- **WebSocket:** after a short greeting, both sides can talk whenever they like.

## Your goals

It's dinner time, and 40,000 customers are watching. During the evening, a customer is in a lift for 40 seconds without a signal, and one server with 20,000 open lines is restarted.

Change one setting at a time, and watch which number moves.
