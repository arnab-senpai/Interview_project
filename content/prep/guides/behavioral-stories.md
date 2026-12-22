---
id: behavioral-stories
title: "Behavioural rounds: turn ordinary work into strong stories"
track: behavioral
kind: chapter
format: lesson
minutes: 45
summary: "What these rounds score, one weak answer rewritten line by line, and how to find six stories in everyday project work, including work in a service company."
sources:
  - { title: "Amazon, Software Development Engineer II interview prep: past behaviour, STAR and metrics", url: "https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii" }
  - { title: "Amazon, Leadership Principles", url: "https://www.aboutamazon.com/about-us/leadership-principles" }
  - { title: "Atlassian, Engineering interviews: the values and manager interviews", url: "https://www.atlassian.com/company/careers/resources/interviewing/engineering" }
  - { title: "Atlassian, Values in action", url: "https://www.atlassian.com/company/careers/resources/culture/values-in-action" }
  - { title: "Google re:Work, A guide to structured interviewing", url: "https://rework.withgoogle.com/intl/en/guides/a-guide-to-structured-interviewing-for-better-hiring-practices" }
  - { title: "Flipkart SDE-2 interview experience, January 2026 (a candidate's post)", url: "https://leetcode.com/discuss/post/8455829/flipkart-sde-2-interview-experience-jan-o8ngx/" }
lastVerified: 2026-12-22
---

## What this round is for

You solved the coding round. Now somebody asks, "Tell me about a time you disagreed with a teammate." There is no correct output, so it feels like small talk. It is not.

The interviewer is asking one thing: **what do you do when work gets hard?** They cannot watch you work, so they ask what you did last time. Google's hiring guide says that questions about past work are good at showing patterns of behaviour. Amazon tells SDE-2 candidates that a significant part of the conversation is about its Leadership Principles, with two or three such questions from each interviewer.

So the round is scored, often with written notes and a scale. You can prepare for it, just as you prepare for graphs.

## What a listener needs

Think of a friend who tells you about a cricket match. "It was tense, we played well, we won." You believe them, but you saw nothing. Another friend says, "We needed nine from the last over, and I had not faced a ball yet." Now you are there.

A good work story has the same four parts. The usual name is **STAR**.

| Part | The question it answers | Share of the time |
|---|---|---|
| **Situation** | What was going on, and why did it matter? | 15% |
| **Task** | What was yours to solve? | 10% |
| **Action** | What did **you** do, and why that way? | 55% |
| **Result** | What changed, and what did you learn? | 20% |

Most weak answers spend half their time on the situation. Most points are in the action.

## A weak answer, and why it is weak

Question: "Tell me about a time you solved a difficult production problem."

> "In my project we had a performance issue in the reporting module. The client was not happy. We analysed the issue and found some slow queries. We worked hard over the weekend and fixed them. The client was happy and appreciated the team."

:::think
Before reading on: write down three questions that this answer leaves open. What would you still not know about this person?
:::

The interviewer still cannot answer any of these:

- **What did you do?** The answer says "we" five times. Four people may have done it.
- **How hard was it?** "Slow" can mean two seconds or twenty minutes.
- **How did you think?** "We analysed the issue" hides the whole story.
- **Did it matter?** "The client was happy" is a feeling. Nothing was measured.

## The same week of work, told well

It is the same project and the same person. Only the telling has changed.

> **Situation.** "I worked on the reporting system of an insurance client. Branch managers opened a daily report at nine every morning. It had grown from 10 seconds to almost 4 minutes, and people had started to keep their own spreadsheets."
>
> **Task.** "My lead asked me to find the cause within the week. We could not change the database server, because another team owned it."
>
> **Action.** "I first timed each step, because everyone had a different theory. Ninety per cent of the time was in one query that ran again for each branch. That is 340 queries for one page. I saw two ways out: cache the report overnight, or fetch all branches in one query. A cache was quicker to build, but managers corrected figures during the morning and needed to see the change. So I wrote the single query, and compared its totals with the old report for the last 30 days. Two days did not match. It turned out that the old report counted cancelled policies twice. I showed that to the client before we went live, so that the change in numbers would not surprise anybody."
>
> **Result.** "The page went from almost 4 minutes to 6 seconds. The spreadsheets stopped within a month. Since then I measure before I listen to theories, and I compare old and new output on real data before I replace anything."

Look at what changed:

1. **Numbers.** 4 minutes, 340 queries, 6 seconds. They make the size of the problem clear.
2. **"I" where it was you.** "We" is fine for the team's work. The decision has to be yours.
3. **A choice with a reason.** Two options, one picked, and what it cost.
4. **Something that went wrong.** The totals did not match. Real work has a bump, and how you handled it is the best part.
5. **A lesson you still use.** Not "I learned teamwork", but a habit.

## "But my work is ordinary"

Many engineers in service companies say this. Their tickets are small, the client decides, and the architecture was fixed years ago. The interviewer does not need a famous system. They need a decision that you made.

Look for the story in these places:

| Ordinary work | The story inside it |
|---|---|
| "I fixed bugs in a legacy module" | Which bug kept coming back? What did you do so that it stayed away? |
| "I did what the client asked" | When did you ask why, and did the request change after that? |
| "I supported production at night" | Which alert was noise? Did you make the next night quieter? |
| "I helped a new joiner" | What did they struggle with, and what did you write down or change for the next one? |
| "We migrated to a new version" | How did you know that nothing had broken? |
| "I followed the team's design" | Where did you doubt it, and whom did you tell? |

When you have no number, count something. How many people used it? How often did it fail? How long did it take by hand? "About thirty people, twice a day" is a number. If you estimate, say so. Do not invent one, because the next question is "how did you measure that?"

:::think
Think of the last three months. When did somebody come to you, by name, with a problem? Why you? That is often your best story.
:::

## Six stories answer most questions

You cannot prepare for every question. You do not have to, because one good story can answer several of them. Prepare six to eight that cover these themes:

1. **A hard technical problem** that you solved.
2. **A disagreement** with a teammate, a lead or a client.
3. **A failure or mistake** that was yours.
4. **Something you did without being asked.**
5. **A tight deadline**, and what you chose to leave out.
6. **Working without clear requirements.**
7. **Helping somebody else** get better.
8. **Pushing for the user** when it was easier not to.

The story bank in this app has a page for each one, with short prompts. Your answers are saved in Notes.

### One story, two companies

Take the reporting story. At Amazon it fits "Dive Deep", because the person timed every step before fixing anything. At Atlassian it fits "Don't #@!% the customer", because the client heard about the changed totals before release. The facts are the same. You change which part gets the most time.

| What the story shows | Amazon's principles | Atlassian's values |
|---|---|---|
| Finding the real cause | Dive Deep | Build with heart and balance |
| Disagreeing with respect | Have Backbone; Disagree and Commit | Open company, no bullshit |
| Owning a mistake | Earn Trust, Ownership | Open company, no bullshit |
| Doing it without being asked | Ownership, Bias for Action | Be the change you seek |
| Helping a teammate | Hire and Develop the Best | Play, as a team |
| Standing up for the user | Customer Obsession | Don't #@!% the customer |

Read the values page of a company in the week before you meet them. Use their idea, not their slogan. "I showed ownership" proves nothing. The story should make them write that word down themselves.

## The hard ones

**A failure.** Pick a real one, with a real cost, that was yours. "I work too hard" ends the conversation. Say what happened, what you did in the first hour, and what is different now. Spend most of the time on the last two.

**A conflict.** Nobody is the villain. Explain the other person's reason so well that they would agree with it. Then say how you decided: a test, a number, a small trial, or a lead who chose. If you lost and later saw that they were right, that is a strong ending.

**"Why are you leaving?"** Say what you want next, in one or two sentences. Do not complain about your manager.

:::qa
? How long should an answer be?
About two minutes, then stop. The interviewer will ask for the part they care about. If you talk for five minutes, they lose the chance to ask, and you lose the points that were waiting in their questions.
? Can I use the same story twice in one day?
With two different interviewers, it is better not to, because they compare notes. That is why you prepare six to eight. If you must, say that you have told it before, and take a different part of it.
? What if I have never had a conflict?
You have. A conflict is not a fight. Somebody wanted to ship on Friday and you wanted one more test. Somebody asked for a change in review and you did not agree. Start from there.
? What if I do not have an example?
Say so, and offer the closest one: "I have not led a team, but I led this release." Then tell that story. An invented story falls apart at the second follow-up question.
? Is it fine to look at notes?
In an online interview, a few words on paper are fine. Reading out sentences is easy to hear, and it sounds worse than a pause.
:::

## Practise it out loud

A story in your head is always good. Say it once, and you find the hole. Record it on your phone, listen once, and fix one thing. Do that twice for each story. It takes ten minutes a day.

:::exercise Rewrite this answer
Question: "Tell me about a time you improved something without being asked."

> "Our deployments were taking a lot of time and there were errors sometimes. So we automated it with a script. Now it is fast and everybody uses it."

Write a stronger version of about 150 words. You may invent the facts for this exercise only. Include a number from before and after, one choice with its reason, one thing that went wrong, and what you do differently now.
--- answer
One possible version:

**Situation.** "We released every second Thursday by following a page of 23 steps by hand. It took two people about three hours, and in about one release out of four somebody missed a step."

**Task.** "Nobody had asked me to change it. I had missed a step myself in March, and we had to roll back at eleven at night."

**Action.** "I did not automate everything at once. I looked at the last ten releases and saw that five of the 23 steps caused every error. I scripted only those five first, and the script stopped and asked before it touched production. The first time, it failed on a colleague's laptop, because it relied on a tool that only I had installed. So I moved it to the build server, where everybody gets the same setup."

**Result.** "After two months a release took 40 minutes and one person, and we had no missed step in the next eight releases. I now start with the step that hurts most, and I test a tool on somebody else's machine first."

Check yours: can a stranger say what **you** decided, and why? If they can only say what the team built, move more words into the action.
:::

## Interview notes

- **What is scored:** what you did, how you decided, and whether you learn. The project itself is only the stage.
- **Shape:** STAR in about two minutes. Give more than half of the time to your action.
- **Every story needs:** one number from before, one from after, a choice with a reason, something that went wrong, and a habit you kept.
- **Say "I"** for your decisions and "we" for the team's work.
- **Bank:** six to eight stories, which cover a hard problem, a disagreement, a failure, initiative, a deadline, unclear requirements, helping somebody and standing up for the user.
- **Failure questions:** real cost, your part in it, the first hour, what is different now.
- **Before each company:** read its values page, and choose which story leads for each value.
- **At the end:** have two questions of your own ready, such as "What does a good first six months look like here?" and "What does the team find hard right now?"
