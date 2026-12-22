---
id: repair-unknown-code
title: "Fix code you have never seen, with an assistant beside you"
track: behavioral
kind: chapter
format: lesson
minutes: 30
summary: "How to find your way in an unknown project, use a coding assistant for small questions, and check its answers before you trust them."
sources:
  - { title: "Amazon on how it assesses software engineers now that they work with AI", url: "https://www.aboutamazon.com/news/workplace/artificial-intelligence-resume-jobs-hiring-amazon" }
  - { title: "AlgoMonster, a preparation site, on Amazon's AI coding assessment (not an official source)", url: "https://algo.monster/ai-coding-interview/amazon" }
lastVerified: 2026-12-22
---

## What this round looks like

You get a project that somebody else wrote. Some of its tests fail, a feature is half finished, and there is an assistant in the side panel. You have about an hour.

One preparation site describes Amazon's version as an existing web app with two or three bugs and some incomplete functions. It says the assistant is good at finding files and often declines to write the whole fix. Companies differ and the format is new, so read what your recruiter sends you.

The round looks like your normal work, and that is the point. Nobody at work hands you an empty file. The skill on show is **finding the cause**, with help, in code that is not yours.

## The first ten minutes: look, do not touch

The strongest wish is to open the first failing test and start changing things. Wait ten minutes. They come back to you later.

1. **Run the tests.** Write down which ones fail. This is your list, and you will compare with it at the end.
2. **Read the README and the tickets.** Tickets say what a person saw. That is a symptom, not a cause.
3. **Find the way in.** Where does a request arrive, and which file does it go to next? Follow one working request from start to end.
4. **Look at the shape of the failures.** Two failing tests may have one cause. A failure in one file may be born in another.

```text
request --> api --> rules --> storage
                     ^
          most bugs live here, and most symptoms show up on the right or the left
```

:::think
A test says "expected 3 items, got 0". Name two very different causes. For each one, what single thing would you look at to rule it out?
:::

## From symptom to cause

Here is a small gym service. The ticket says: "Members with a monthly pass are refused on their last day."

```python
def is_valid(pass_, today):
    return pass_.starts <= today < pass_.ends


def buy_month(member, today):
    return Pass(member, starts=today, ends=today + timedelta(days=30))
```

The quick change is `today <= pass_.ends`. The test goes green. But is `ends` the last day, or the first day without a pass? One look at the other places that use `ends` decides it:

```python
def receipt(pass_):
    return f"Valid until {pass_.ends - timedelta(days=1)}"
```

So `ends` is the first day **without** a pass, and `is_valid` is right. The receipt is right too. The pass has 30 days: today and 29 more. The ticket came from `buy_month`, because the price list promises 31 days.

If you change `is_valid`, that test passes, and every weekly pass now has a free day. You would have moved the bug to somebody else.

Before you change a line, say this sentence out loud:

> It fails because **this line** does **this**, and it should do **that**. I know because **I saw** it.

If you cannot fill in the last part, you have a guess. Print a value, or write a two-line test, and look.

## Ask the assistant narrow questions

An assistant answers the question that you ask. A wide question gets a confident story. A narrow one gets something you can check.

| Wide, hard to check | Narrow, quick to check |
|---|---|
| "Fix the failing test." | "Which functions change `ends`? List file and line." |
| "What is wrong with this project?" | "Follow a call to `buy_month`. Which files does it pass through?" |
| "Write the missing feature." | "These are the three rules from the comment. Which of them does my code not cover?" |
| "Is this right?" | "Give me five dates that would break `is_valid`, with the answer you expect." |

Three habits help:

- **Give it the rule, not only the test.** A test shows one case. If the assistant sees only the test, it writes code for that one case.
- **Ask for places before you ask for changes.** "Where" can be checked in seconds. "Rewrite this" cannot.
- **One bug at a time.** Mixed questions give mixed changes, and then you do not know which change did what.

## Check what comes back

Treat each answer like a change from a colleague you met this morning. It is probably helpful, and you still read it.

1. **Does it match your cause?** If you said "the end date" and the change is in the receipt, one of you is wrong. Find out who.
2. **Read every line of it.** If you cannot explain a line, do not keep it. The interviewer may ask about exactly that line.
3. **Look for what it touched on the way.** Renamed things, a `try` that hides errors, a changed test. Take those out.
4. **Run all the tests,** not only the red one. Compare with your list from the first ten minutes.
5. **Try one case that no test has:** an empty input, the same call twice, the edge of a range.

:::think
The assistant suggests wrapping the failing call in `try` and `except`, and returning an empty list. The test is green. What did the user of this service just lose?
:::

## Spend the hour on purpose

| Minutes | What you do |
|---|---|
| 0 to 10 | Run the tests, read the tickets, follow one request |
| 10 to 40 | One bug at a time, the clearest first. Stuck for ten minutes? Write down what you know and take the next one |
| 40 to 52 | The unfinished feature. Read its rules, look for helpers that exist, copy the style of the code around it |
| 52 to 60 | All the tests, a last look at your changes, and one sentence per bug: cause and fix |

Leaving a bug open is fine when you can say what you know about it. Four half-changed files are not.

:::qa
? May I use the assistant in every company's round?
No. Some rounds forbid it, and using one there ends the process. Do what the invitation says, and ask when it says nothing.
? What if the assistant refuses to write the fix?
Then ask it for places, for explanations and for test cases. Finding the cause was your job anyway, and a fix is often one line.
? Should I write tests?
Yes, small ones. A test that shows the bug before your change, and passes after it, is the best proof that you found the cause.
? The code is ugly. Should I clean it up?
Not in this hour. Fix the cause with the smallest change that is honest, and say aloud what you would clean up later.
? I don't know this language or framework well.
Choose the one that you know best, if you have the choice. If not, ask the assistant about the syntax, and keep the thinking for yourself.
:::

:::exercise Find the cause before you fix it
A library charges a fine for books that come back late. The ticket says: "I paid a fine twice for the same book." The failing test returns a book late, calls `close_day` two evenings in a row, and expects one fine of 10.

```python
def give_back(loan, today):
    loan.returned = today
    if today > loan.due:
        loan.late_days = (today - loan.due).days


def close_day(loans, accounts):
    for loan in loans:
        if loan.returned and loan.late_days:
            accounts[loan.member] += loan.late_days * 5
```

Write down four things:

1. The cause in one sentence, with what you saw as proof.
2. Two narrow questions that you would ask an assistant before you change anything.
3. A change that makes the test green and is still wrong.
4. Your fix.
--- answer
1. `close_day` adds the fine for every returned late loan, every evening, and nothing records that it was charged. The proof is in the loop: it reads `returned` and `late_days`, and changes neither.
2. For example: "Which functions read or write `late_days`? List file and line." and "Where else is `close_day` called?"
3. Setting `loan.late_days = 0` after charging. The test passes, and the member's history now says the book was on time. Any page that shows late returns has lost its data.
4. Record the charge: add a `fined` field that starts as `False`, charge only when it is `False`, and set it to `True` in the same step. The history stays, and a second run charges nothing.
:::

## Now do it for real

The app has three broken projects: **Tiffin**, **Clinic** and **Notifier**. You download one, open it in your own editor, and use whichever assistant you normally use. Each has failing tests, bugs from tickets and one unfinished feature. When you stop the clock, you get hidden tests and the story of every bug. They are on the Practice tab under "Repair a project".

## Interview notes

- **Ten minutes of looking first:** run the tests, write down the failures, read the tickets, follow one working request.
- **Name the cause in one sentence** before you change a line, with something you saw as proof.
- **Ask narrow questions:** where, which, list, give me cases. Give the rule and not only the test.
- **Read every line you accept.** You will have to explain it.
- **Run everything after each fix,** and try one case that no test has.
- **Traps:** patching the place where the symptom shows, hiding an error with `try`, changing a shared function for one caller, waiting for the assistant to do it all.
