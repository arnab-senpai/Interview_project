A workshop repairs bikes. People bring them in, and mechanics repair them, but not everybody can do everything.

Write one class, `Workshop(mechanics)`. `mechanics` is a dictionary from a name to the set of jobs that this person can do, for example `{"asha": {"brakes", "wheel"}}`.

- `bring(owner, job)`: returns the number of the repair. All are different. If nobody at all can do this job, it's a `ValueError`
- `finish(number)`: the mechanic is done
- `collect(number, owner)`: the owner picks up the bike. Nobody else can
- `cancel(number, owner)`: only the owner, and only while the repair is still waiting
- `status(number)`: `"waiting"`, `"in work"`, `"ready"`, `"collected"` or `"cancelled"`
- `mechanic(number)`: the name, or `None` if nobody has worked on it
- `listeners`: a list of functions. Each is called with `(number, status)` whenever a status changes, and also when a bike is brought in, with `"waiting"`

**Who does what?** Each mechanic has at most one bike at a time. If a free one can do the job when the bike comes in, they start **at once**. If there are several, it's the first in the dictionary. When a mechanic becomes free, they take the **oldest** waiting repair that they can do.

Everything that isn't allowed is a `ValueError`: a wrong status, a wrong owner, an unknown number. And then nothing changes.
