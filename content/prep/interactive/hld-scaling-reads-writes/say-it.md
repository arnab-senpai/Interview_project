The most common mistake with this question is starting at the end: "We split the database." That's the most expensive step. Go from cheap to expensive, and say at each step **what it costs**.

**Too many reads**

| Step | What it costs |
| --- | --- |
| An index, or a better query | slightly slower writes |
| A cache | copies can be old |
| Copies of the database | they're a little behind |
| A second table, made for this one question | it has to be kept up to date |

**Too many writes**

| Step | What it costs |
| --- | --- |
| Gather and write together | a crash loses the last second |
| A queue in front | it's done later, and not at once |
| Split by a key | questions across all parts get slow |

You've met all of them in their own lessons. Here it's about the **order**.
