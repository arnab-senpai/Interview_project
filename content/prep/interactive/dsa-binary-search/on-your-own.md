Thali Grocery sends parcels with one van. The parcels have to be loaded **in the order of the list**. On each day the van makes one trip. It takes parcels from the front of the list until the next one would be too much.

`weights` has the weight of each parcel in kg.

Write `min_capacity(weights, days)`: the smallest van, in kg, that delivers everything within `days` days.

- `min_capacity([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5)` gives `15`
- `min_capacity([3, 2, 2, 4, 1, 4], 3)` gives `6`
- There can be 10,000 parcels of up to 500 kg each.
