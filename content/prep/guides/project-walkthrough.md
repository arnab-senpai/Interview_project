---
id: project-walkthrough
title: "Explain a system you built"
track: behavioral
kind: chapter
format: lesson
minutes: 45
summary: "How to walk an interviewer through one real project in five minutes, draw it, and answer the questions that follow, even when your part of it was small."
sources:
  - { title: "Atlassian, Engineering interviews: the manager interview asks about a past project or two", url: "https://www.atlassian.com/company/careers/resources/interviewing/engineering" }
  - { title: "Flipkart SDE-2 interview experience, January 2026: a project deep dive with the hiring manager (a candidate's post)", url: "https://leetcode.com/discuss/post/8455829/flipkart-sde-2-interview-experience-jan-o8ngx/" }
  - { title: "Amazon, Software Development Engineer II interview prep: the what, the how and the why of your decisions", url: "https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii" }
lastVerified: 2026-12-22
---

## Why they ask

"Tell me about something you built." It sounds like the easy question. Then, ten minutes later, somebody asks why you chose that database, and the honest answer is that it was already there.

Hiring managers like this question because it is hard to fake. In a design round you talk about a system that does not exist. Here you talk about one that you know better than they do. If you cannot explain your own system, they will not trust your answer about a new one.

Atlassian tells engineers to be ready to discuss a past project or two: who they worked with, the technical challenges, and the business reason. A Flipkart candidate in January 2026 had a deep dive into their own project in the hiring manager round, on technical decisions and challenges.

## Pick the right project

Choose the one where you can answer "why" the most times, not the most famous one. A good project has:

- **A user** you can name, even if it is another team.
- **A part that was yours**, from the problem to production.
- **One hard decision**, where another choice was possible.
- **Something you would change today.**

:::think
Name two projects. For each one, write one decision that was yours and one alternative that you did not take. If you cannot fill in both for a project, choose the other one.
:::

## The five-minute walk

Go from the outside in, like showing somebody a house. Start at the street, not at the wiring.

| Minute | Say | Example |
|---|---|---|
| 1 | Who uses it, and what problem it solves | "Shops use it to see which orders have not been paid out to them." |
| 2 | Its size | "About 2,000 shops, 60,000 orders a day, five people on the team." |
| 3 | The picture: three to six boxes, and one request through them | "An order event arrives here, we match it with the bank file here, and the shop sees it here." |
| 4 | Your part, and the hardest decision in it | "I owned the matching. The hard part was that the bank file can arrive twice." |
| 5 | How it turned out, and what you would change | "Mismatches fell from 300 a week to 20. Today I would keep the raw files, because twice we needed them." |

Then stop, and let them choose where to go deeper.

### Draw it while you talk

Even on a call, share a screen or hold up paper. Six boxes are enough. Follow **one** request from start to end. An interviewer can remember one path, and cannot remember fifteen services.

Here is a picture that is good enough:

```text
order events --> queue --> matcher --> ledger table --> shop page
                             ^
bank file (daily) --> loader-+
```

## Say which part was yours

You do not have to own the whole system. You have to be exact about it.

- Weak: "We used Kafka and microservices."
- Strong: "The queue was already there. I wrote the matcher that reads from it, and I chose to store each bank line before matching it."

If something was decided before you joined, say so, and then say what you think of it: "It was chosen before my time. For our size, a table with a job would have done. It did help when the bank was late." That is an honest answer, and it shows judgement, which is what they are looking for.

## The questions that follow

They come in a few kinds. Prepare a short answer to each one, for your own project.

| They ask | They want to hear |
|---|---|
| "Why this database?" | The queries it serves, and the option you did not take |
| "What happens when that box is down?" | What the user sees, what is lost, how it recovers |
| "What if traffic grows ten times?" | Which part breaks first, with a number, and the first thing you would do |
| "How did you know that it worked?" | What you measured, before and after |
| "What went wrong in production?" | One real incident, the cause, and what changed afterwards |
| "What would you do differently?" | A specific thing with a reason, not "write more tests" |
| "Who disagreed with this design?" | The other view, told fairly, and how it was settled |

:::think
Answer the ten-times question for your own project now. Which part breaks first? Is it the database, a job that runs too long, or a call to another team's service? Try to give a number.
:::

:::qa
? My project is under an NDA. What can I say?
Describe the shape, not the client: "a large insurance company", "a file of about a million lines". You can explain a decision without names or real figures. If you cannot give a number, give a ratio, such as "it became five times faster".
? I only worked on one small part.
Then explain the whole system in one minute and your part in four. A small part that you understand all the way down is better than a large one that you only watched.
? What if they know the technology better than I do?
Good. Say what you know, say where it stops, and say how you would find out. "I have not looked at how it does that inside. I saw this effect, and I would start with its logs."
? Should I talk about technologies or the business?
Start with the business, because it explains the decisions. Name a technology when you reach the decision that needed it.
? Can I use a side project?
Yes, if you had users or a real constraint. A freshly graduated engineer can use a college project or an internship, and be just as exact about their own part.
:::

:::exercise Prepare your own walkthrough
Write this for one of your projects, in Notes or on paper. Keep each answer to two or three sentences.

1. Who uses it, and what could they not do before?
2. Its size: users, requests or files a day, and people on the team.
3. Four to six boxes, and one request through them.
4. The part that was yours.
5. The hardest decision: two options, your choice, the reason and what it cost.
6. One thing that went wrong in production.
7. What breaks first at ten times the load.
8. What you would do differently, and why you did not do it then.

Then say it out loud with a timer. Stop at five minutes, wherever you are.
--- answer
There is no single right answer. Use this list to check your own.

- Somebody outside your team would understand minute 1 without asking what a word means.
- There are at least three numbers, and you can say where each one came from.
- The picture has no more than six boxes, and you can follow one request with your finger.
- The word "I" appears in the decision, and the option you did not take gets a fair sentence.
- The incident has a cause and a change that came out of it, not only a fix.
- The answer about ten times the load names one part, not "everything".
- You finished within five minutes. Most people need two attempts to get there.
:::

## Interview notes

- **Five minutes:** user and problem, size, the picture with one request, your part and its hardest decision, the result and what you would change.
- **Be exact about your part.** "It was there before me, and here is what I think of it" is a strong answer.
- **Bring numbers:** users, volume, time before and after, team size. Say when one is an estimate.
- **Prepare seven follow-ups:** why this store, what if a box is down, ten times the load, how you measured, what went wrong, what you would change, who disagreed.
- **When you do not know,** say where your knowledge stops and how you would find out.
- **The same project feeds your stories.** The hardest decision, the incident and the disagreement are three stories for the behavioural round.
