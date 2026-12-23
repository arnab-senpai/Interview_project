import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { toast } from "sonner";
import { api } from "../api/client";
import { prepApi, type MistakeTag, type PatternLesson, type PrepDay, type PrepDayItem, type PrepPlanResponse, type PrepProblem, type PrepTask, type PrepToday, type PrepWeek } from "../api/prep";
import { readLastRead, type LastRead } from "../utils/lastRead";
import { markLessonRead, readLessons } from "../utils/lessonsRead";
import { CheckinCard, WelcomeBackCard, paceLine } from "./PaceCards";
import { CoveredSoFar } from "./CoveredSoFar";
import { LogAttemptButton, PRACTICE_KINDS, ProblemRow, TaskRow, day, longDay, problemKind, taskAction, taskKind, todayIso, useTaskDone, weekdayName, type TaskActions } from "./PrepParts";
import { TodayHighlights } from "./notes/GuideHighlights";
import { NotesSheetButton } from "./notes/NotesSheetButton";

const NEW_PROBLEM_MINUTES = 25;
const RESOLVE_MINUTES = 20;
const REVIEW_MINUTES = 10;
const WRAP_MINUTES = 10;

type TodayTask = PrepTask & { why?: string | null; summary?: string };
type TodayProblem = PrepProblem & { why?: string | null };

/** One thing on today's list, in the order a visit runs: warm up, learn, then practise. */
type Work =
  | { type: "resolve"; id: string; minutes: number; problem: TodayProblem }
  | { type: "review"; id: string; minutes: number; cards: number }
  | { type: "lesson"; id: string; minutes: number; lesson: PatternLesson }
  | { type: "problem"; id: string; minutes: number; problem: TodayProblem }
  | { type: "task"; id: string; minutes: number; task: TodayTask };

const COUNTS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** "12 problems and 4 tasks" */
function openWork(u: NonNullable<PrepToday["unfinished"]>): string {
  return [u.problems && plural(u.problems, "problem"), u.tasks && plural(u.tasks, "task")].filter(Boolean).join(" and ");
}

/** "Two lessons and one problem", from what is on the list. */
function workSummary(list: Work[]): string {
  const kinds = new Map<string, number>();
  const add = (word: string) => kinds.set(word, (kinds.get(word) ?? 0) + 1);
  for (const w of list) {
    if (w.type === "resolve") add("re-solve");
    else if (w.type === "review") add("review");
    else if (w.type === "lesson") add("lesson");
    else if (w.type === "problem") add("problem");
    else if (!PRACTICE_KINDS.has(w.task.kind)) add("lesson");
    else add({ problem: "design problem", design: "timed design", mock: "mock", check: "check", drill: "drill", study: "lesson" }[w.task.kind]);
  }
  const parts = [...kinds].map(([word, n], i) => {
    const count = COUNTS[n] ?? String(n);
    return `${i ? count.toLowerCase() : count} ${word}${n === 1 ? "" : "s"}`;
  });
  return parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}` : parts[0] ?? "";
}

/** The raised surface at the top of the page: the one thing to start now. */
function NextUp({ line, minutes, title, children, actions }: { line: string; minutes?: number; title: React.ReactNode; children?: React.ReactNode; actions: React.ReactNode }) {
  return (
    <section className="next-up" aria-labelledby="next-up-title">
      <div className="next-up-line">
        <span>{line}</span>
        {minutes ? <span>{minutes} min</span> : null}
      </div>
      <h2 id="next-up-title">{title}</h2>
      {children}
      <div className="next-up-actions">{actions}</div>
    </section>
  );
}

function NextTask({ task, line, onChanged, actions, children }: { task: TodayTask; line: string; onChanged: () => void; actions: TaskActions; children?: React.ReactNode }) {
  const { toggle, ask } = useTaskDone(task, onChanged);
  const action = taskAction(task, actions);
  const lesson = !PRACTICE_KINDS.has(task.kind) && Boolean(task.guideId || task.topicId);
  return (
    <NextUp
      line={line}
      minutes={task.minutes}
      title={task.title}
      actions={
        <>
          {action && (
            <button className="btn-primary" onClick={action.go}>
              {children ? "Continue reading" : lesson ? "Start the lesson" : action.label === "Start" ? "Start" : `Go to ${action.label.toLowerCase()}`}
            </button>
          )}
          <button className={action ? "btn-secondary" : "btn-primary"} onClick={toggle}>
            Mark as done
          </button>
          {ask}
        </>
      }
    >
      {children ?? (task.summary && <p>{task.summary}</p>)}
    </NextUp>
  );
}

/** The first item of today's list, enlarged. */
function NextWork({ work, lastRead, tags, refresh, onLessonRead, actions }: { work: Work; lastRead: LastRead | null; tags: MistakeTag[]; refresh: () => void; onLessonRead: (id: string) => void; actions: TaskActions }) {
  const place = lastRead && (
    <>
      <p>{lastRead.section ? `You stopped at "${lastRead.section}", part ${lastRead.index + 1} of ${lastRead.count}.` : "You opened this earlier."}</p>
      {lastRead.count > 0 && (
        <div className="next-up-progress" role="progressbar" aria-valuenow={Math.round(((lastRead.index + 1) / lastRead.count) * 100)} aria-valuemin={0} aria-valuemax={100} aria-label="How far you have read">
          <span style={{ width: `${((lastRead.index + 1) / lastRead.count) * 100}%` }} />
        </div>
      )}
    </>
  );
  const start = place ? "Pick up where you left off" : "Start here";
  switch (work.type) {
    case "resolve":
    case "problem": {
      const p = work.problem;
      const again = work.type === "resolve";
      return (
        <NextUp
          line={`${start}. ${problemKind(p)}`}
          minutes={work.minutes}
          title={again ? `Re-solve ${p.title}` : p.title}
          actions={
            <>
              <a className="btn-primary" href={p.url} target="_blank" rel="noreferrer">
                Open on LeetCode
              </a>
              <LogAttemptButton p={p} tags={tags} onLogged={refresh} className="btn-secondary" />
            </>
          }
        >
          <p>
            {again
              ? "From a blank editor, before anything new. Recalling it now is what makes it stick."
              : `${p.why ? `${p.why}. ` : ""}Set a timer for 25 minutes, then log how it went, even if you didn't finish.`}
          </p>
        </NextUp>
      );
    }
    case "review":
      return (
        <NextUp
          line={`${start}. Review`}
          minutes={work.minutes}
          title={`${plural(work.cards, "review card")} due`}
          actions={
            <button className="btn-primary" onClick={() => actions.onNavigate({ name: "review" })}>
              Start the review
            </button>
          }
        >
          <p>Quick questions from what you finished earlier.</p>
        </NextUp>
      );
    case "lesson":
      return (
        <NextUp
          line={`${start}. Problem-solving lesson`}
          minutes={work.minutes}
          title={work.lesson.title}
          actions={
            <>
              <button className="btn-primary" onClick={() => actions.onOpenGuide(work.lesson.guideId)}>
                {place ? "Continue reading" : "Start the lesson"}
              </button>
              <button className="btn-secondary" onClick={() => onLessonRead(work.lesson.guideId)}>
                Mark as done
              </button>
            </>
          }
        >
          {place || <p>{work.lesson.summary}</p>}
        </NextUp>
      );
    case "task":
      return (
        <NextTask key={work.id} task={work.task} line={`${start}. ${taskKind(work.task)}${work.task.why ? `. ${work.task.why}` : ""}`} onChanged={refresh} actions={actions}>
          {place || undefined}
        </NextTask>
      );
  }
}

/** A row that has no page of its own in the plan: a pattern's lesson, the review cards, the wrap-up. */
function PlainRow({ check, title, sub, minutes, children }: { check?: React.ReactNode; title: string; sub: string; minutes?: number; children: React.ReactNode }) {
  return (
    <motion.li layout="position" className="work-row">
      {check ?? <span className="work-nocheck" />}
      <div className="work-text">
        <div className="work-title">{title}</div>
        <div className="work-sub">{sub}</div>
      </div>
      <span className="work-min">{minutes ? `${minutes} min` : ""}</span>
      <div className="work-actions">{children}</div>
    </motion.li>
  );
}

function WorkItem({ work, tags, refresh, onLessonRead, actions }: { work: Work; tags: MistakeTag[]; refresh: () => void; onLessonRead: (id: string) => void; actions: TaskActions }) {
  switch (work.type) {
    case "resolve":
      return <ProblemRow p={work.problem} tags={tags} onLogged={refresh} minutes={work.minutes} />;
    case "problem":
      return <ProblemRow p={work.problem} tags={tags} onLogged={refresh} minutes={work.minutes} note={work.problem.why ?? undefined} />;
    case "task":
      return <TaskRow t={work.task} onChanged={refresh} actions={actions} />;
    case "review":
      return (
        <PlainRow title={`${plural(work.cards, "review card")} due`} sub="Quick questions from what you finished earlier" minutes={work.minutes}>
          <button className="btn-secondary work-btn" onClick={() => actions.onNavigate({ name: "review" })}>
            Start
          </button>
        </PlainRow>
      );
    case "lesson":
      return (
        <PlainRow
          check={<button className="prep-check" aria-pressed={false} aria-label={`Mark ${work.lesson.title} done`} onClick={() => onLessonRead(work.lesson.guideId)} />}
          title={work.lesson.title}
          sub="Lesson. Read it before the first problem that uses it"
          minutes={work.minutes}
        >
          <button className="btn-secondary work-btn" onClick={() => actions.onOpenGuide(work.lesson.guideId)}>
            Open
          </button>
        </PlainRow>
      );
  }
}

function List({ children }: { children: React.ReactNode }) {
  return (
    <ul className="work-list">
      <AnimatePresence initial={false}>{children}</AnimatePresence>
    </ul>
  );
}

function dayRight(d: PrepDay): string {
  if (d.state === "today") return "Today";
  if (d.state === "done") return "Done";
  if (d.state === "behind") return `${d.left} left`;
  return d.minutes ? `${d.minutes} min` : "";
}

/** Items of earlier days that today has no room for. */
function Waiting({ day: d, week, tags, refresh, actions }: { day: NonNullable<PrepToday["day"]>; week: PrepWeek | null; tags: MistakeTag[]; refresh: () => void; actions: TaskActions }) {
  if (!d.waiting.length) return null;
  const from = new Set(d.waiting.map((i) => i.why));
  const more = d.carried - d.carriedShown - d.waiting.length;
  const free = week?.days.find((x) => x.catchUp && x.day > d.day);
  const strip = (i: PrepDayItem & { why: string }) => ({ ...i, why: from.size === 1 ? null : i.why });
  return (
    <section aria-labelledby="waiting-title">
      <h2 id="waiting-title" className="day-h2">
        {from.size === 1 ? [...from][0] : "Left from earlier days"}
      </h2>
      <p className="day-note">
        {free ? `These wait for free time, or for ${weekdayName(free.startDate)}, which is kept free.` : "These wait for free time."} Do one today if you have room.
      </p>
      <List>
        {d.waiting.map((i) =>
          i.type === "task" ? (
            <TaskRow key={i.id} t={strip(i) as TodayTask} onChanged={refresh} actions={actions} />
          ) : (
            <ProblemRow key={i.id} p={i} tags={tags} onLogged={refresh} minutes={NEW_PROBLEM_MINUTES} note={strip(i).why ?? undefined} />
          ),
        )}
      </List>
      {more > 0 && (
        <p className="day-note">
          And {more} more.{" "}
          <button className="link-btn" onClick={() => actions.onNavigate({ name: "plan" })}>
            See them in the plan
          </button>
        </p>
      )}
    </section>
  );
}

/** Home: what to do today, in order, with the next thing enlarged. */
export const TodayView: React.FC<TaskActions> = (actions) => {
  const [plan, setPlan] = useState<PrepPlanResponse | null>(null);
  const [today, setToday] = useState<PrepToday | null>(null);
  const [week, setWeek] = useState<PrepWeek | null>(null);
  const [tags, setTags] = useState<MistakeTag[]>([]);
  const [reviewDue, setReviewDue] = useState(0);
  const [short, setShort] = useState(false);
  const [lastRead, setLastRead] = useState<LastRead | null>(null);
  const [read, setRead] = useState<string[]>(readLessons);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const p = await prepApi.plan();
      setPlan(p);
      setLastRead(readLastRead());
      if (!p.plan) return;
      const [t, d] = await Promise.all([prepApi.today(short), prepApi.dsa()]);
      setToday(t);
      setTags(d.mistakeTags);
      // Before the start date, week 1 doubles as a warm-up list.
      if (t.state === "active" || t.state === "not_started") prepApi.week(t.state === "active" ? t.week : 1).then(setWeek, () => setWeek(null));
      api.getReviewQueue(1).then((q) => setReviewDue(Math.min(q.due, Math.max(0, q.dailyCap - q.reviewedToday))), () => setReviewDue(0));
    } catch (e) {
      setError((e as Error).message);
    }
  }, [short]);

  useEffect(() => {
    void load();
  }, [load]);

  const refresh = useCallback(() => void load(), [load]);

  const onLessonRead = (id: string) => setRead(markLessonRead(id));

  const list = useMemo<Work[]>(() => {
    const card = (kind: string) => today?.cards.find((c) => c.kind === kind);
    const tasks = (card("tasks")?.tasks ?? []) as TodayTask[];
    const task = (t: TodayTask): Work => ({ type: "task", id: t.id, minutes: t.minutes, task: t });
    const out: Work[] = [
      ...(card("resolve")?.problems ?? []).map((p): Work => ({ type: "resolve", id: p.id, minutes: RESOLVE_MINUTES, problem: p })),
      ...(reviewDue > 0 && !today?.short ? [{ type: "review", id: "review", minutes: REVIEW_MINUTES, cards: reviewDue } as Work] : []),
      ...(card("dsa")?.lessons ?? []).filter((l) => !read.includes(l.guideId)).map((l): Work => ({ type: "lesson", id: l.guideId, minutes: l.minutes, lesson: l })),
      ...tasks.filter((t) => !PRACTICE_KINDS.has(t.kind)).map(task),
      ...(card("dsa")?.problems ?? []).map((p): Work => ({ type: "problem", id: p.id, minutes: NEW_PROBLEM_MINUTES, problem: p })),
      ...tasks.filter((t) => PRACTICE_KINDS.has(t.kind)).map(task),
    ];
    // A lesson that was opened and not finished comes first.
    const open = lastRead ? out.findIndex((w) => guideOf(w) === lastRead.guideId) : -1;
    return open > 0 ? [out[open], ...out.slice(0, open), ...out.slice(open + 1)] : out;
  }, [today, reviewDue, read, lastRead]);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!plan) return <div className="learn-home"><div className="learn-loading">Loading today…</div></div>;

  if (!plan.plan) {
    return (
      <div className="learn-home day-page">
        <h1 className="page-title">{longDay(todayIso())}</h1>
        <NextUp
          line="Welcome"
          title="Set up your plan first"
          actions={
            <button className="btn-primary" onClick={() => actions.onNavigate({ name: "plan" })}>
              Set up the plan
            </button>
          }
        >
          <p>Pick a start date and your hours a week. Each day's work comes from it.</p>
        </NextUp>
      </div>
    );
  }
  if (!today) return <div className="learn-home"><div className="learn-loading">Loading today…</div></div>;

  const active = today.state === "active";
  const resolveCard = today.cards.find((c) => c.kind === "resolve");
  const minutes = list.reduce((s, w) => s + w.minutes, 0);
  const next = list[0];
  const rest = list.slice(1);
  const d = today.day;
  const ahead = d?.ahead;

  const wrapUp = d && (
    <>
      <NotesSheetButton
        kind="day"
        sourceId={`w${d.week}d${d.day}`}
        sourceTitle={`Week ${d.week}, day ${d.day}: ${d.title}`}
        label="Write"
        className={next || ahead ? "btn-secondary work-btn" : "btn-primary"}
        startOpen
        emptyHint="What clicked today, and what to tell yourself tomorrow."
      />
      <button className={next || ahead ? "btn-secondary work-btn" : "btn-secondary"} onClick={() => actions.onNavigate({ name: "mistakes" })}>
        Mistakes
      </button>
    </>
  );

  return (
    <div className="learn-home day-page">
      <div className="day-grid">
        <div className="day-main">
          <header>
            <h1 className="page-title">{longDay(today.date)}</h1>
            {active && (
              <p className="page-sub">
                {next ? (
                  <>
                    {short ? "The short version: " : ""}
                    {short ? workSummary(list).toLowerCase() : workSummary(list)}, {minutes} minutes, then {WRAP_MINUTES} to wrap up.{" "}
                  </>
                ) : d?.catchUp ? (
                  "A day kept free to catch up, and nothing is left over. "
                ) : (
                  "Everything for today is done. "
                )}
                {(next || short) && (
                  <button className="link-btn" onClick={() => setShort((v) => !v)}>
                    {short ? "Show the full day" : "I only have 20 minutes"}
                  </button>
                )}
              </p>
            )}
            {active && d?.note && <p className="page-sub">{d.note}</p>}
          </header>

          {active && today.pace?.checkin && <CheckinCard pace={today.pace} onChanged={refresh} />}
          {active && today.welcomeBack && (
            <WelcomeBackCard wb={today.welcomeBack} onReview={() => actions.onNavigate({ name: "review" })}>
              {today.welcomeBack.problem && (
                <List>
                  <ProblemRow p={today.welcomeBack.problem} tags={tags} onLogged={refresh} note="You solved it before" />
                </List>
              )}
            </WelcomeBackCard>
          )}

          {active && next && <NextWork work={next} lastRead={lastRead && guideOf(next) === lastRead.guideId ? lastRead : null} tags={tags} refresh={refresh} onLessonRead={onLessonRead} actions={actions} />}
          {active && !next && ahead && (
            <NextUp
              line="If you have more time"
              title={`Get ahead on ${weekdayName(ahead.startDate)}: ${ahead.title}`}
              actions={
                <button className="btn-secondary" onClick={() => actions.onNavigate({ name: "plan" })}>
                  See it in the plan
                </button>
              }
            >
              <p>{ahead.left === 1 ? "One item is" : `${ahead.left} items are`} planned for that day. You can also stop here.</p>
            </NextUp>
          )}
          {active && !next && !ahead && (
            <NextUp line={`Last step, ${WRAP_MINUTES} min`} title="Wrap up" actions={wrapUp}>
              <p>Write down your main mistake, and one line for tomorrow.</p>
            </NextUp>
          )}
          {!active && (
            <NextUp
              line={today.state === "not_started" ? "Coming up" : today.state === "paused" ? "On a break" : "Plan finished"}
              title={
                today.state === "not_started"
                  ? `Your plan starts on ${longDay(today.startsOn!)}`
                  : today.state === "paused"
                  ? `Paused since ${longDay(today.pausedOn!, false)}`
                  : today.unfinished?.items
                  ? `Your plan's last day has passed, with ${plural(today.unfinished.items, "item")} still open`
                  : "Your plan is done"
              }
              actions={
                <>
                  {today.state === "paused" && (
                    <button className="btn-primary" onClick={() => void prepApi.resume().then(refresh, (e) => toast.error((e as Error).message))}>
                      Resume the plan
                    </button>
                  )}
                  {today.state === "finished" && today.unfinished?.newEndDate && (
                    <button className="btn-primary" onClick={() => void prepApi.replan().then(refresh, (e) => toast.error((e as Error).message))}>
                      Take until {day(today.unfinished.newEndDate)}
                    </button>
                  )}
                  {today.state === "not_started" && (
                    <button className="btn-primary" onClick={() => void prepApi.savePlan({ startDate: todayIso() }).then(refresh, (e) => toast.error((e as Error).message))}>
                      Start today instead
                    </button>
                  )}
                  <button
                    className={today.state === "finished" && !today.unfinished?.newEndDate ? "btn-primary" : "btn-secondary"}
                    onClick={() => actions.onNavigate(today.state === "finished" ? { name: "practice" } : { name: "plan" })}
                  >
                    {today.state === "not_started" ? "See week 1" : today.state === "paused" ? "See the plan" : "Go to practice"}
                  </button>
                </>
              }
            >
              <p>
                {today.state === "not_started"
                  ? "Look over week 1 in the plan, or read a lesson early."
                  : today.state === "paused"
                  ? `You are in week ${today.week}. Nothing falls behind until you resume, and the plan's dates move by the weeks you were away.`
                  : today.unfinished?.items
                  ? `Still open: ${openWork(today.unfinished)}. Take more time and the plan picks up at the first week with open work. Everything you finished stays done.`
                  : "Keep re-solving what comes due, and run a last mock before the real interviews."}
              </p>
              {today.state === "finished" && Boolean(today.unfinished?.titles.length) && (
                <ul>
                  {today.unfinished!.titles.map((t) => (
                    <li key={t}>{t}</li>
                  ))}
                  {today.unfinished!.tasks > today.unfinished!.titles.length && <li>and {plural(today.unfinished!.tasks - today.unfinished!.titles.length, "more task")}</li>}
                </ul>
              )}
            </NextUp>
          )}

          {active && (next || ahead) && (
            <section aria-labelledby="after-title">
              <h2 id="after-title" className="day-h2">
                {next ? "After that" : "Before you stop"}
              </h2>
              <List>
                {rest.map((w) => (
                  <WorkItem key={w.id} work={w} tags={tags} refresh={refresh} onLessonRead={onLessonRead} actions={actions} />
                ))}
                <PlainRow key="wrap" title="Wrap up" sub="Your main mistake, and one line for tomorrow" minutes={WRAP_MINUTES}>
                  {wrapUp}
                </PlainRow>
              </List>
              {!short && Boolean(resolveCard?.waiting) && (
                <p className="day-note">
                  Two re-solves a day is enough. {resolveCard!.waiting} more {resolveCard!.waiting === 1 ? "waits" : "wait"} for the next days{resolveCard!.clearsOn ? `, all done by ${day(resolveCard!.clearsOn)}` : ""}.
                </p>
              )}
            </section>
          )}
          {active && !short && <TodayHighlights onOpenGuide={actions.onOpenGuide} />}
          {active && !short && d && <Waiting day={d} week={week} tags={tags} refresh={refresh} actions={actions} />}

          {today.state === "not_started" && week && (
            <section aria-labelledby="early-title">
              <h2 id="early-title" className="day-h2">
                Start early
              </h2>
              <p className="day-note">From week 1. Anything you finish now counts when the plan starts.</p>
              <List>
                {week.tasks
                  .filter((t) => !t.done)
                  .slice(0, 6)
                  .map((t) => (
                    <TaskRow key={t.id} t={t} onChanged={refresh} actions={actions} />
                  ))}
              </List>
            </section>
          )}
        </div>

        <aside className="day-side" aria-label="This week and your progress">
          {week && (
            <section aria-labelledby="week-title">
              <div className="day-side-head">
                <h2 id="week-title">
                  Week {week.week} of {today.plan.weeks}
                </h2>
                <button className="link-btn" onClick={() => actions.onNavigate({ name: "plan" })}>
                  Open the plan
                </button>
              </div>
              <ol className="week-rows">
                {week.days
                  .filter((x) => !x.off)
                  .map((x) => (
                    <li key={x.day} aria-current={x.state === "today" ? "date" : undefined}>
                      <span>{x.label}</span>
                      <span>{x.catchUp ? "Free, to catch up" : x.title}</span>
                      <span>{dayRight(x)}</span>
                    </li>
                  ))}
              </ol>
            </section>
          )}
          <CoveredSoFar readiness={today.readiness} rhythm={today.rhythm} line={paceLine(today.pace)} />
        </aside>
      </div>
    </div>
  );
};

/** The guide a list item opens, if any: Today puts the one being read first. */
function guideOf(w: Work): string | null {
  return w.type === "lesson" ? w.lesson.guideId : w.type === "task" ? w.task.guideId : null;
}
