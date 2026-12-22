Beside each door on each floor, there are two buttons: up and down. So there are two kinds of wishes:

- **Inside the lift:** "to floor 8". Only the floor matters.
- **Outside:** "I'm on floor 6 and want to go **down**." The floor and the direction matter.

Now a lift is on its way from 3 to 9. On floor 6, somebody has pressed "down". Should it stop?

**No.** They'd get in and ride up to 9 first. And those inside would wait for nothing. It drives past, and picks them up on the way back.

You know it from the road: you don't get on a bus on the wrong side of the street, even if it's the right number.

## One small thing per tick

The class `Car` has a method `tick`. Each time, it does **one** of these three things:

| If … | then it … |
| --- | --- |
| it stops here | opens the door |
| somebody waits ahead | drives one floor |
| neither | turns around |

You've written this before, with a loop. `tick` and `ahead` are finished. Look at what's missing.

```task
not-my-way
```

```task
one-light
```
