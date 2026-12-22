A weather service warns of storms. People say for which region they want to know, and how bad it has to be.

Regions have dots, from large to small: `india`, `india.kerala`, `india.kerala.kochi`. The severities are, from mild to bad: `"yellow"`, `"orange"`, `"red"`.

Write one class, `Warnings(clock)`. `clock()` returns the time in seconds.

- `subscribe(region, lowest, channel)`: `channel` is a function that takes one text. It hears about its region and **everything below it**, from the severity `lowest` on. An unknown severity is a `ValueError`
- `warn(region, severity, text)`: calls every channel that has to hear it with `"RED india.kerala: storm"`, so the severity in capitals, the region and the text. It returns how many channels it **reached**. An unknown severity is a `ValueError`
- `failed`: how often a channel didn't work. If one raises an `Exception`, the others still get their warning

**No repeats:** if the same region, severity and text were sent less than **600** seconds ago, it's sent to nobody, and `warn` returns 0. The 600 seconds count from the last time it was really sent.
