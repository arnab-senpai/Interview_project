The time limit works. But PayCo is still down, and now every customer waits for two seconds and **then** gets an error. That goes on for the whole evening, 21 times a second.

By the tenth failure, you know what the eleventh will say.

## The idea: the fuse box

If something is wrong with a cable at home, the fuse switches off. It doesn't repair the cable. It stops the trouble from spreading, and you can see at once that something is wrong. Later you switch it on again to **test**. If the fault is still there, it switches off again.

| | What happens to a call |
| --- | --- |
| Closed (normal) | It goes through, and failures are counted |
| Open | It's refused at once, and nobody waits |
| After 15 seconds | One call goes through as a test |

There's no example this time. You counted errors in a row when you built the load balancer. New here is the **way back**.

```task
open-it
```

```task
try-one
```
