**CityPark takes bookings now.** A booking has a plate, a floor, and extras such as charging, washing or valet. After a few months the code looks like this:

`Booking("KA-01", 1, None, True, False, None, True)`

What does the second `True` mean? The person who wrote it doesn't know any more. Last week a car was washed that should have been charged.

## The idea: ordering a sandwich

At the counter you say one thing at a time: rye bread, paneer, mint. The order grows. Only when you say "that's all" does somebody check it and make it.

## Watch the order

```replay
sandwich
```

## Now the booking

`Booking` is ready. It's frozen, so nobody can change a finished booking. You write the part that collects the choices.

```task
chain
```

```task
check-at-the-end
```
