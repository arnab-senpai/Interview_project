---
id: lld-problem-template
title: "The LLD problem template: 60 to 90 minutes, seven steps"
track: lld
kind: template
minutes: 15
summary: "Use the same seven steps for every LLD problem, with a time budget for each, so the round never ends with half the code."
sources:
  - { title: "Python docs, unittest", url: "https://docs.python.org/3/library/unittest.html" }
lastVerified: 2026-12-08
---

## The seven steps and their time (for a 75-minute round)

| Step | Minutes | What you produce |
| --- | --- | --- |
| 1. Clarify requirements | 5 | 4 to 6 functional requirements, 2 or 3 constraints, and what is out of scope |
| 2. Entities and relations | 5 | nouns become classes, verbs become methods |
| 3. Class diagram | 7 | main classes, relationships, multiplicity |
| 4. Key flows | 5 | one sequence for the main use case |
| 5. Patterns and why | 3 | name each pattern and the change it protects against |
| 6. Code | 40 | runnable code, one small test, the main flow working end to end |
| 7. Extensions | 10 | answers to two "what if" questions |

If you are behind at minute 30, stop drawing and code the main flow. Working code beats a perfect diagram.

## Step 1: questions worth asking

- Who are the actors (customer, admin, system)?
- What are the 3 or 4 operations that must work?
- Is it one process in memory, or must it survive restarts? (Usually in memory.)
- Is there concurrency? Two people booking the same seat, or one counter shared by many threads?
- What does "done" look like for this round: interfaces only, or runnable code?

Write the answers at the top of your file as a comment. It anchors the interviewer, and it reminds you.

## Step 6: code layout

```text
lld/<problem>/
  models.py      # dataclasses and enums: plain data
  services.py    # the classes with behaviour
  main.py        # a short demo of the main flow
  test_<problem>.py
```

In a single-file round, keep the same order inside one file: enums, models, interfaces, implementations, a demo under `if __name__ == "__main__":`.

## Self-review checklist (tick it after every problem)

- Each class has one reason to change.
- A new variant (vehicle, payment method, level) is a new class, not an edit to an if/elif.
- Shared state is touched in one place, and that place is safe under concurrency if the problem has any.
- Money is an integer in the smallest unit; time comes from an injected clock.
- Errors are raised with a clear message, not printed and ignored.
- The main flow runs, and one test proves it.
- I can name the patterns I used and what each one protects.

## Language

Python by default. For problems that are about threads (thread-safe rate limiter, movie booking with seat holds, pub-sub), the plan uses Java, and each of those tasks says why.

## After the round

Log the task in the Plan tab with how it felt (shaky, OK, solid). Write one line in Notes: the thing you would do first next time.
