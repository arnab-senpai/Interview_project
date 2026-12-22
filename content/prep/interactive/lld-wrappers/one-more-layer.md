CityPark's gate works with price rules. There's an hourly rate and a weekend rate, and both have the method `fee(vehicle, hours)`.

Now the owner says: "Members get 20% off. On **every** rule."

You could write `MemberHourlyRate` and `MemberWeekendRate`. But then comes a tax, and then a cap for the day. Soon you have a class for every combination.

## The idea: a phone in a case

A phone in a case is still a phone. You can put another cover on top. Each layer adds one thing, and you still make calls in the same way.

## Watch the layers

```replay
shout
```

Did you see how the question goes in through all layers, and how the answer changes on its way out?

## Now the prices

`HourlyRate` and `WeekendRate` are ready.

```task
discount
```

```task
cap
```

Later, you can step through a charge from CityPark once more:

```scene
decorator-discount
```
