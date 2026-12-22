CAP is one of the most misused words in interviews. Three sentences keep you safe:

- **It's only about the cut.** On a normal day, CAP says nothing.
- **You don't choose "CA".** Cables break, whether you like it or not. You only choose what you do then.
- **You choose for each feature**, and often even for each request.

For the normal day, there's a longer word: **PACELC**. If there's a **P**artition, choose **A**vailability or **C**onsistency. **E**lse, choose **L**atency or **C**onsistency. In plain words: even when nothing is broken, being sure of the newest value costs time.

Some examples, with their default settings:

| System | During a cut | On a normal day |
| --- | --- | --- |
| Cassandra | answers | quick, perhaps old |
| Cassandra with QUORUM | the smaller side refuses | waits for the majority |
| DynamoDB, normal reads | reads answer, writes need the leader | quick, perhaps old |
| Google Spanner | the smaller side refuses | waits, always the newest |

Look at the first two lines: it's the same database. The choice is a setting.
