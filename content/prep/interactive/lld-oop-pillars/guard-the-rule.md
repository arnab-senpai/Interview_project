CityPark is the parking lot of a mall. Its first gate program kept the spots in a list of dicts:

`{"id": "A2", "size": 2, "plate": "KA-07"}`

One evening a colleague fixed something by hand and wrote `spots[1]["plate"] = "KA-09"`. There was already a car in that spot. The program forgot KA-07, and its driver couldn't get out.

The rule "one car in one spot" was written down in the gate program. But the **data** was open to everybody, so anyone could walk around the rule.

## The idea: a cash machine

You can't reach into a cash machine and take the notes. You ask it, and it checks your balance first. The money and the rule that protects it are in the same box.

A **class** is such a box. It has data, and methods that are the only way to change it.

## Watch it on a different problem

```replay
water-tank
```

## Now the parking spot

```task
park-once
```

```task
leave-once
```
