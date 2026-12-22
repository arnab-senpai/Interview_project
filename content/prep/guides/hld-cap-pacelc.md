---
id: hld-cap-pacelc
title: "Consistency, CAP and PACELC"
track: hld
kind: chapter
minutes: 45
summary: "What 'consistent' means (a ladder from linearizable to eventual), what CAP really says (only during a partition, and only about linearizability), why PACELC is the more useful question day to day (latency versus consistency when nothing is broken), and quorums: when R + W > N makes a read see the latest write."
sources:
  - { title: "Seth Gilbert and Nancy Lynch, Brewer's conjecture and the feasibility of consistent, available, partition-tolerant web services (ACM SIGACT News, 2002)", url: "https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf" }
  - { title: "Eric Brewer, CAP twelve years later: how the rules have changed (2012)", url: "https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/" }
  - { title: "Daniel Abadi, Consistency tradeoffs in modern distributed database system design (IEEE Computer, 2012)", url: "https://cs.umd.edu/~abadi/papers/abadi-pacelc.pdf" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 9: Consistency and Consensus" }
  - { title: "Marc Brooker, Dynamo, DynamoDB, and Aurora DSQL (2025)", url: "https://brooker.co.za/blog/2025/08/15/dynamo-dynamodb-dsql.html" }
  - { title: "Amazon DynamoDB docs, read consistency", url: "https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html" }
lastVerified: 2026-12-22
---

## Why this comes up

Every HLD round with more than one database copy reaches this question: "a user posts, refreshes, and the post is missing; is that acceptable?" Saying "CAP, so we pick AP" is the answer interviewers hear most and like least. This chapter gives you the vocabulary to say exactly which guarantee you need, for which feature, and what it costs. It builds on last week's replication chapter: replicas are why any of this exists.

## The consistency ladder

From strongest to weakest. Each step down is cheaper and faster, and allows one more surprise.

| Model | The promise | A surprise it allows | Typical cost |
|---|---|---|---|
| Linearizable | Behaves like one copy: once a write is acknowledged, every later read anywhere sees it | None | Every write and read goes through a leader or a quorum; cross-region writes pay a round trip |
| Sequential | Everyone sees all writes in the same order, possibly late | You may read an old value | Still needs a single order |
| Causal | If B depends on A (a reply to a post), nobody sees B without A | Unrelated writes appear in different orders to different people | Track dependencies (version vectors) |
| Read-your-writes | You always see your own writes | Others may not see them yet | Route a user's reads to the leader for a short while, or carry a version token |
| Monotonic reads | You never see time go backwards | Data may be stale, but not staler than last time | Pin a user to one replica |
| Eventual | If writes stop, all copies converge | Anything stale, in any order, for a while | Cheapest; any replica answers |

Most products need a mix: linearizable for "is this username taken" or "is this seat sold", read-your-writes for "I just edited my profile", and eventual for like counts and feeds.

## CAP, stated precisely

The theorem (Gilbert and Lynch, 2002): when the network is **partitioned** (some nodes cannot reach others), a system cannot be both **consistent** (here meaning linearizable) and **available** (every request to a node that is up gets a non-error answer). It must refuse some requests (CP) or answer some with possibly stale data (AP).

What people get wrong:

- **It is only about partitions.** When the network is healthy, CAP says nothing. "We chose AP" does not explain why reads are stale on a normal Tuesday.
- **P is not optional.** Networks do partition, so a distributed system does not "choose CA". The real choice is what to do when it happens.
- **C in CAP is linearizability**, not the C in ACID (which is about constraints).
- **It is per operation, not per product.** Brewer's own 2012 follow-up says so: one system can refuse writes to a seat during a partition (CP) while serving the menu from any replica (AP).

## PACELC: the question that matters every day

Abadi (2012): if there is a **P**artition, choose **A** or **C**; **E**lse, when running normally, choose **L**atency or **C**onsistency. The else half is the daily trade-off: waiting for replicas to agree costs time on every request, partition or not.

| System (default setup) | During a partition | Normally | Why |
|---|---|---|---|
| Single-leader SQL, reads from the leader, synchronous replica | PC | EC | Writes wait for the replica; the minority side cannot accept writes |
| Same, reads from async replicas | PC | EL | Follower reads are fast and may be stale |
| Cassandra with default settings | PA | EL | No leader; any one replica can answer a read or accept a write |
| Same, with QUORUM reads and writes | PC | EC | You traded latency for consistency per request |
| DynamoDB, default reads | Writes PC, reads PA | EL | Writes go through a leader and wait for a majority; default reads come from any replica and may be stale |
| Same, with strongly consistent reads | PC | EC | The leader answers, so you see every finished write |
| Google Spanner | PC | EC | Paxos per shard plus TrueTime; it pays latency on every write |

Don't mix up two similar names. **Dynamo** is the leaderless store in Amazon's 2007 paper, and Cassandra follows it. **DynamoDB** is the AWS service, which has a leader for each partition.

Note how two pairs of rows are the same database with different settings. That is the real-world lesson: in modern stores the choice is often a parameter, per request.

## Quorums: when does a read see the latest write?

With N copies, a write waits for W acknowledgements and a read asks R copies and takes the newest version. If **R + W > N**, every read set overlaps every write set in at least one copy, so the read sees the newest acknowledged write. N = 3, W = 2, R = 2 is the usual choice: it survives one copy down for both reads and writes. W = 1, R = 1 is fast but can read stale data.

```python
from itertools import combinations

def always_sees_latest(n: int, w: int, r: int) -> bool:
    """Check every possible write set and read set of N replicas."""
    replicas = range(n)
    for write_set in combinations(replicas, w):
        for read_set in combinations(replicas, r):
            versions = {i: (2 if i in write_set else 1) for i in replicas}  # v2 reached only the write set
            if max(versions[i] for i in read_set) != 2:
                return False
    return True

assert always_sees_latest(3, 2, 2)          # R + W = 4 > 3: overlap guaranteed
assert always_sees_latest(3, 3, 1)          # write all, read one: fast reads, a down node blocks writes
assert not always_sees_latest(3, 1, 1)      # R + W = 2: a read can miss the write
assert not always_sees_latest(5, 2, 3)      # R + W = 5 = N: no overlap guaranteed

def tolerates(n: int, w: int, r: int) -> tuple[int, int]:
    """How many copies can be down while writes, and reads, still succeed."""
    return n - w, n - r

assert tolerates(3, 2, 2) == (1, 1)
assert tolerates(5, 3, 3) == (2, 2)
```

The fine print to mention once: quorums alone are not full linearizability. Sloppy quorums (writing to a stand-in node during a failure), concurrent writes resolved by last-write-wins clocks, and a failed write that reached some copies can all still surprise a reader. Systems that need true linearizability use consensus (Raft, Paxos) instead, which is last week's replication chapter.

## How to use this in a design round

- Go feature by feature. "Seat booking and payments: linearizable, so a single leader per shard and we refuse writes if we lose it. Feed and like counts: eventual, served from replicas and cache. Profile edits: read-your-writes, by reading from the leader for a few seconds after a write."
- Give the cost each time. "Strong reads go to the leader, so the leader takes all of that read load and cross-region users wait about 100 ms more."
- Name the partition behaviour explicitly. "If a region is cut off, it keeps serving reads from its replica (stale) but refuses bookings."
- Avoid "we use Cassandra so we are AP". Say which consistency level each query uses.

## Check yourself

- A cache in front of the database: which rung of the ladder does a read from it give you?
- Why is "we chose CA" not a real answer for a system spread over several machines?
- N = 5. Pick W and R so reads always see the latest write and two copies may be down for both.
- Where on the ladder does "I posted a comment and do not see it after refresh" sit, and what is the cheapest fix?
