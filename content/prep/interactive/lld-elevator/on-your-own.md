At an airport, one small train drives back and forth on a straight line. The stations are 0, 1, 2 and so on. The train has only a few seats.

Write one class, `Train(seats)`. At the start it stands at station 0, and its direction is up.

- `wait(person, start, end)`: a person stands at station `start` and wants to go to `end`. If both are the same, it's a `ValueError`
- `at`: the station where the train is
- `arrived`: a list of the people who have reached their station, in order
- `tick()`: the train does the **first** of these things that fits, and only that:
  1. **Open the doors**, if somebody wants to get out here, or if somebody here may get in. First all who are at their station get out, and then the others get in
  2. **Drive** one station, if somebody in the train or on a platform is further ahead in its direction
  3. **Turn around**, if anybody is left at all

Only people who want to go in the train's **direction** may get in, and only while there's a seat. Whoever called `wait` first gets in first. People also get out in the order in which they got in.

If nobody is there, `tick()` does nothing.
