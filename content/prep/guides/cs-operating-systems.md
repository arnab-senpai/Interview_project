---
id: cs-operating-systems
title: "Operating systems, from a restaurant kitchen"
track: cs
kind: chapter
format: lesson
minutes: 45
summary: "Processes and threads, who gets the processor, virtual memory, races and deadlock: the parts of operating systems that entry-level interviews and online assessments ask about."
sources:
  - { title: "Remzi and Andrea Arpaci-Dusseau, Operating Systems: Three Easy Pieces (free online book)", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/" }
  - { title: "SDE internship interview experience, early 2026: 15 multiple-choice questions on OS, DBMS and memory in the online assessment (a candidate's post)", url: "https://leetcode.com/discuss/post/7703521/title-sde-internship-interview-experienc-sbqj/" }
  - { title: "The kitchen and its timings are made up for this lesson" }
lastVerified: 2026-12-22
---

## Before you start

You need nothing but some Python. If you studied operating systems at college, read the bold sentences and go to the exercises.

Why it is asked: entry-level assessments sometimes include short multiple-choice questions on operating systems and databases. One candidate reported 15 of them in an assessment in early 2026. In interviews it comes up as a follow-up: "You used threads here. What can go wrong?"

## The situation: one cook, twelve orders

A small kitchen has one cook and twelve open orders. Every guest is sure that somebody is cooking for them right now. In truth the cook stirs one pot, moves to the next, puts bread in the oven, and comes back.

Your laptop does the same. It has a few processor cores and hundreds of running programs. The **operating system** decides who gets a core, for how long, and which part of the memory belongs to whom.

:::think
The bread needs 20 minutes in the oven. What should the cook do in that time? And what would happen to the other guests if the cook stood in front of the oven and waited?
:::

## Processes and threads

A **program** is a recipe in a book. A **process** is that recipe being cooked: it has its own counter, its own ingredients, and somebody working on it. If you start the same program twice, you get two processes.

A **thread** is one pair of hands inside a process. A process has at least one. Two threads in the same process stand at the same counter and share the ingredients.

| | Two processes | Two threads of one process |
| --- | --- | --- |
| Memory | Separate. One cannot see the other's | Shared. Both see the same objects |
| Talking to each other | Needs a channel: a file, a pipe, the network | Just read and write the same variable |
| If one crashes | The other goes on | Usually the whole process ends |
| Cost to start and switch | Higher | Lower |
| Main danger | Slower to share data | Two threads change the same thing at the same time |

**Say it in one sentence: a process owns memory, and threads share it.**

A browser is a good example. It runs web pages in separate processes, so that one broken page does not take the others down. Inside one page, several threads share the work.

Each thread does have something of its own: its **stack**, with the functions it is in and their local variables. The **heap**, where objects live, is shared.

## Who gets the core

The cook works on one order at a time. The **scheduler** is the part of the operating system that picks which one. A process is in one of three states:

```text
             picked by the scheduler
   READY  ------------------------->  RUNNING
     ^    <-------------------------     |
     |         its time is up            |  asks for a file, the network, ...
     |                                   v
     +------------------------------  WAITING
              the answer is here
```

- **Ready:** could run, and waits for a core.
- **Running:** has a core.
- **Waiting,** or blocked: cannot go on until something arrives. It needs no core in the meantime, like bread in the oven.

Putting one thread aside and taking up another is a **context switch**. The system stores where the first one was and loads where the second one was. The switch does no useful work, so switching a thousand times a second for nothing is waste.

Three ways to choose who is next:

| Method | Idea | Weakness |
| --- | --- | --- |
| First come, first served | In the order they arrived | One long job holds up all the short ones |
| Shortest job first | The quickest one first | A long job may wait for ever, and you rarely know the length |
| Round robin | Each gets a short turn, then goes to the back | Turns too short: mostly switching. Too long: feels like first come |

Real systems mix these, with priorities on top.

:::think
A program downloads 50 files. With one thread it takes 50 seconds, and nearly all of that is waiting for the network. Would ten threads help on a computer with a single core?
:::

Yes. A waiting thread needs no core, so ten downloads can wait at the same time. If the program were calculating instead of waiting, ten threads on one core would not make it faster. **Threads help with waiting. More cores help with calculating.**

One Python detail that interviewers like: in the usual Python build, only one thread runs Python code at any moment, because of a lock called the GIL. Threads still help with waiting. For heavy calculation, people use several processes.

## Memory: everybody thinks they are alone

Each process sees its own long row of addresses, starting near 0, as if it owned the whole machine. These are **virtual addresses**. For each one, the system keeps a table that says where the data really is.

Memory is handed out in fixed blocks called **pages**, often 4 KB each. The table goes page by page: "page 7 of this process is in block 1,203 of the real memory".

This buys three things:

1. **Protection.** A process has no entry for somebody else's memory, so it cannot touch it.
2. **No gaps to manage.** A process needs 100 blocks, and they can be anywhere.
3. **More than you have.** A page that nobody uses can be moved to disk, and brought back later.

When a program touches a page that is not in memory, that is a **page fault**. The system pauses the program, brings the page in, and lets it go on. A few faults are normal. If memory is so short that pages go out and come back all the time, the computer does little else. That is called **thrashing**, and it is the reason for a laptop that freezes with 90 tabs open.

## When two threads touch the same thing

Two waiters share one tip jar and one note with the total. Both read "100". Each adds 20 and writes "120". The jar has 140 in it, and the note says 120.

```python
total = 100

first_reads = total           # waiter 1 looks at the note
second_reads = total          # waiter 2 looks before waiter 1 has written
total = first_reads + 20
total = second_reads + 20

assert total == 120           # 20 is gone
```

This is a **race condition**: the result depends on who is faster. It appears once in a thousand runs, which makes it hard to find.

The piece of code that must not be shared is the **critical section**. A **lock**, also called a mutex, protects it: one thread takes the lock, reads, changes, writes, and gives the lock back. The other one waits at the door.

A **semaphore** is a counter instead of a door. It lets up to N threads in, for example at most 10 database connections. **A lock is one key. A semaphore is a box with N keys.**

## Deadlock: two cooks, one pan, one lid

Cook A holds the pan and waits for the lid. Cook B holds the lid and waits for the pan. Both are polite. Nobody ever eats.

A deadlock needs **four things at once**:

1. **Mutual exclusion:** only one can hold a thing at a time.
2. **Hold and wait:** you keep what you have while you wait for more.
3. **No preemption:** nobody can take it away from you.
4. **Circular wait:** A waits for B, and B waits for A, perhaps with more in between.

Take away one of the four, and it cannot happen. The usual choice in code is the fourth: **everybody takes the locks in the same order.** If both cooks reach for the pan first, one gets it, and the other waits with empty hands.

:::qa
? Is a thread always better than a process, because it is cheaper?
No. If the parts should not be able to break each other, or need several cores in Python, take processes. If they work on the same data all the time, take threads.
? What is the difference between concurrency and parallelism?
Concurrency: several things are in progress. One cook with twelve orders. Parallelism: several things happen at the same moment. Two cooks. You can have the first without the second.
? What is the difference between a deadlock and starvation?
In a deadlock nobody in the circle can ever go on. In starvation the system works, and one unlucky thread never gets its turn.
? What is a system call?
A program asking the operating system for something it may not do itself, such as reading a file or opening a connection.
? How deep do I have to go?
For most software roles, as deep as this page, with one example of your own for each idea. Kernel and embedded roles go much further.
:::

## Try it

:::exercise Who is stuck?
`waits_for` says which thread waits for which other one. `{"A": "B", "B": "A", "C": "A"}` means: A waits for B, B waits for A, and C waits for A. A thread that is not a key waits for nobody, so it will finish.

Write `in_deadlock(waits_for, thread)`. It returns `True` when the thread is **part of a circle**: if you follow the arrows from it, you come back to it. Here A and B are. C is not. It will wait for ever too, but it is not in the circle.
--- starter python
```python
def in_deadlock(waits_for: dict[str, str], thread: str) -> bool:
    ...   # your code
```
--- examples
```python
def test_two_wait_for_each_other():
    """A and B form a circle"""
    assert in_deadlock({"A": "B", "B": "A", "C": "A"}, "A") is True

def test_a_free_thread():
    """A waits for B, and B waits for nobody"""
    assert in_deadlock({"A": "B"}, "A") is False
```
--- tests
```python
def test_waiting_outside_the_circle():
    """C waits for the circle of A and B, and is not in it. Your loop must still end"""
    assert in_deadlock({"A": "B", "B": "A", "C": "A"}, "C") is False

def test_a_long_circle():
    """A, B, C and D in one circle"""
    waits = {"A": "B", "B": "C", "C": "D", "D": "A"}
    assert all(in_deadlock(waits, t) for t in "ABCD")

def test_waits_for_itself():
    """A thread that takes the same simple lock twice waits for itself"""
    assert in_deadlock({"A": "A"}, "A") is True

def test_nobody_waits():
    """No arrows at all"""
    assert in_deadlock({}, "A") is False
```
--- hint
Start at the thread and follow the arrows with a `while` loop. When does the walk end?
--- hint
There are three ends: you are back at the start, you reach a thread that waits for nobody, or you reach a thread that you have already seen. Remember the seen ones in a set.
--- answer
```python
def in_deadlock(waits_for: dict[str, str], thread: str) -> bool:
    seen = set()
    here = waits_for.get(thread)
    while here is not None and here not in seen:
        if here == thread:
            return True
        seen.add(here)
        here = waits_for.get(here)
    return False
```
Databases do this for real. They keep a picture of who waits for whom, look for a circle, and stop one of the transactions in it.
:::

:::exercise Say it out loud
Answer each in at most three sentences, as you would in an interview.

1. What happens when you double-click a program?
2. A web server answers 200 requests at once on 8 cores. How is that possible?
3. Your service freezes from time to time, with no processor load at all. What do you suspect?
--- answer
1. The system creates a process, gives it its own virtual memory, loads the code into it, and puts its first thread on the ready list. The scheduler then gives it a core.
2. Most requests are waiting, for the database or the network, and a waiting request needs no core. Only the few that calculate at this moment use the 8 cores.
3. A deadlock, or all threads waiting for the same slow thing, such as a database that does not answer. No load means that nobody is running. I would look at what each thread is waiting for.
:::

## Your toolbox

- A process owns memory. Threads share it.
- Ready, running, waiting. A waiting thread needs no core.
- Threads help with waiting, and more cores help with calculating.
- Virtual memory: each process has its own addresses, and a table leads to the real ones, page by page.
- Race: the result depends on who is faster. A lock lets one in, a semaphore lets N in.
- Deadlock needs four conditions. Take the locks in one order, and the circle cannot close.

## Interview notes

### The questions they ask

**Process or thread, what is the difference?** A process has its own memory, and threads of one process share it. So threads are cheaper and share data easily, and they need locks. A crash in one process leaves the others alone.

**What is a context switch, and why does it cost something?** Saving the state of one thread and loading another's. It does no useful work, and afterwards the processor's caches hold the wrong data.

**What are the states of a process?** Ready, running and waiting, besides new and finished. From waiting it goes to ready, not straight to running.

**What is virtual memory?** Each process has its own addresses, which a page table maps to real memory. It gives protection, and lets rarely used pages live on disk.

**What is a page fault?** The page is not in memory. The system loads it and the program goes on. It is not an error by itself.

**What is a race condition, and how do you prevent it?** Two threads read and write the same data, and the result depends on the timing. Protect the critical section with a lock, or do not share the data.

**Mutex or semaphore?** A mutex lets one thread in, and the thread that took it gives it back. A semaphore counts, and lets up to N in.

**What are the four conditions for deadlock, and how do you avoid it?** Mutual exclusion, hold and wait, no preemption, circular wait. Take the locks in one fixed order, or give up after a timeout.

**Stack or heap?** The stack holds each thread's function calls and local variables, and cleans up by itself. The heap holds objects that live longer, and is shared by the threads.
