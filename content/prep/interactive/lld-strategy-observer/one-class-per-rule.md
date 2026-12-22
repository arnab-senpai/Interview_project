CityPark's exit gate works out what each driver pays. On Monday the owner said "charge 50% more on weekends", and someone added a flag and an `if`. It's in the editor, and it works.

On Wednesday it's a members' discount. On Friday, a night price. Each one adds a flag, a branch and an edit to every caller. Look at what is really happening:

- **What keeps changing:** how the price is worked out.
- **What stays the same:** check the hours, charge the driver.

Both live in one method, so every price change opens the code that works.

## The idea: a charger with swappable plugs

A phone charger has a plug that clicks off. In another country you change the plug, not the charger. It works because every plug fits the **same socket**.

In code, the socket is a method name. Any object with that method fits.

## Watch it on a different problem

A delivery app charges by distance, except in a free week. `Cart` holds a rule and asks it. Step through it, and watch which object does the work.

```replay
delivery-fee
```

## Now the parking gate

Do it in two small moves, so that you always have code that runs. First write the rules. Then plug one in.

```task
write-the-rules
```

```task
checkout-holds-one
```
