**The staffing team has a question.** For each day, how many days is it until a **busier** one? They want to hire riders in time.

| Day | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Orders | 73 | 74 | 75 | 71 | 69 | 72 | 76 | 73 |
| Answer | 1 | 1 | 4 | 2 | 1 | 1 | 0 | 0 |

You could look ahead from every day, but that's O(n²).

Turn it around. Don't look ahead. Let the days **wait**. When a busy day comes, it answers everybody who was waiting for it.

## Watch it on a different problem

People stand in a line, and a camera looks at them from the end. A person can't be seen when someone at least as tall stands closer to the camera. Who is visible?

```replay
in-line
```

Look at the stack: it always goes **down** from bottom to top. Whoever would break that is already hidden.

## Now the days

The people were forgotten when they were hidden. Your days get **an answer** at that moment.

```task
answer-them
```
