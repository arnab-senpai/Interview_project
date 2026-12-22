Some databases, such as Cassandra, have **no leader**. You write to several machines and read from several machines. Nobody has to take over, because nobody was in charge.

But then a machine can have an old value and not know it. How do you find the newest?

## The idea: ask enough people

Three friends want to go to the cinema, and the time has changed. If the news has reached **two** of them, and you ask **two** of them, then at least one of the people you ask has heard it. It can't be any other way: there are only three.

If you ask only one, you may pick the one who doesn't know.

- **w** is the number of machines that must have a write.
- **r** is the number of machines you ask when you read.

Set both. Your goals: never an old value, and it should all still work when **one machine is broken**.
