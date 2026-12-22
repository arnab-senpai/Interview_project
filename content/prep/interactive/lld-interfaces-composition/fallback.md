**CityPark's app team calls:** "Push fails about once in a hundred times. Then the driver gets no receipt at all. Can you send an SMS when that happens?"

You could put a `try` into `Notifier`. But then `Notifier` knows about push and SMS again, and the lamp has a bulb glued in.

Think about the socket instead. What if the plan B is **itself something that fits the socket**?

There's no example this time. You have seen both halves: an object that holds parts, and a part that keeps a promise.

```task
try-the-first
```
