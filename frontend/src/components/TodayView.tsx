import React, { useCallback, useEffect, useMemo, useState } from "react";
import { NotesSheetButton } from "./notes/NotesSheetButton";
import { AnimatePresence, motion } from "framer-motion";
import { toast } from "sonner";
import { ArrowRight, BookOpen, CalendarDays, CheckCircle2, Clock, Dumbbell, NotebookPen, RefreshCw, Sunrise, Target } from "lucide-react";
import { api } from "../api/client";
import { CheckinCard, RhythmCard, ShortDayToggle, WelcomeBackCard, paceLine } from "./PaceCards";
import { prepApi, type MistakeTag, type PatternLesson, type PrepPlanResponse, type PrepProblem, type PrepTask, type PrepToday, type PrepWeek } from "../api/prep";
import { LogAttemptButton, PRACTICE_KINDS, ProblemRow, TaskRow, day, todayIso, type TaskActions } from "./PrepParts";
import { readLastRead, type LastRead } from "../utils/lastRead";
import { SurveySheet } from "./SurveySheet";
import { TodayHighlights } from "./notes/GuideHighlights";
import { PlanSettingsPanel } from "./PlanSettingsPanel";

/** "12 problems and 4 tasks" */
function openWork(u: NonNullable<PrepToday["unfinished"]>): string {
  const n = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;
  return [u.problems && n(u.problems, "problem"), u.tasks && n(u.tasks, "task")].filter(Boolean).join(" and ");
}

interface TodayViewProps extends TaskActions {}

type BlockId = "warm" | "learn" | "practise" | "wrap";
type TodayTask = PrepTask & { why?: string | null };

const BLOCK_LABEL: Record<BlockId, string> = { warm: "Warm up", learn: "Learn", practise: "Practise", wrap: "Wrap up" };
const BLOCK_ICON: Record<BlockId, typeof Sunrise> = { warm: Sunrise, learn: BookOpen, practise: Target, wrap: NotebookPen };
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const WEEKDAYS_LONG = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

function scrollToBlock(id: BlockId) {
  document.getElementById(`block-${id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
}

/** The one next thing to do, so a visit starts in five seconds instead of a scan of the page. */
function ContinueCard({
  today,
  lastRead,
  warmProblems,
  reviewDue,
  learn,
  lessons,
  newProblems,
  practiceTasks,
  tags,
  refresh,
  actions,
  sheet,
}: {
  sheet: { seed: string; lift: number; hills: number; mark: number };
  today: PrepToday;
  lastRead: LastRead | null;
  warmProblems: PrepProblem[];
  reviewDue: number;
  learn: TodayTask[];
  lessons: PatternLesson[];
  newProblems: PrepProblem[];
  practiceTasks: TodayTask[];
  tags: MistakeTag[];
  refresh: () => void;
  actions: TaskActions;
}) {
  const reading = lastRead ? [...learn, ...lessons].find((t) => t.guideId === lastRead.guideId) : undefined;
  let kicker = "";
  let title = "";
  let sub = "";
  let progress: number | null = null;
  let primary: React.ReactNode = null;
  let secondary: React.ReactNode = null;

  if (reading && lastRead) {
    kicker = "Pick up where you left off";
    title = `Continue: ${reading.title}`;
    sub = lastRead.section ? `You stopped at "${lastRead.section}", section ${lastRead.index + 1} of ${lastRead.count}.` : "You opened this earlier today.";
    progress = lastRead.count ? Math.round(((lastRead.index + 1) / lastRead.count) * 100) : null;
    primary = (
      <button className="btn-primary today-cta" onClick={() => actions.onOpenGuide(lastRead.guideId)}>
        Continue reading <ArrowRight size={14} aria-hidden />
      </button>
    );
  } else if (warmProblems.length > 0) {
    const p = warmProblems[0];
    kicker = "Warm up first";
    title = `Re-solve ${p.title}`;
    sub = "From a blank editor, before anything new. Recall now makes it stick for weeks.";
    primary = (
      <a className="btn-primary today-cta" href={p.url} target="_blank" rel="noreferrer">
        Open on LeetCode <ArrowRight size={14} aria-hidden />
      </a>
    );
    secondary = <LogAttemptButton p={p} tags={tags} onLogged={refresh} label="Log it" />;
  } else if (reviewDue > 0) {
    kicker = "Warm up first";
    title = `${reviewDue} review card${reviewDue === 1 ? "" : "s"} due`;
    sub = "Five minutes of recall from chapters you finished.";
    primary = (
      <button className="btn-primary today-cta" onClick={() => actions.onNavigate({ name: "review" })}>
        Start review <ArrowRight size={14} aria-hidden />
      </button>
    );
  } else if (lessons.length > 0) {
    const l = lessons[0];
    kicker = "Learn";
    title = l.title;
    sub = `${l.minutes} min of reading, then the first problems of this pattern.`;
    primary = (
      <button className="btn-primary today-cta" onClick={() => actions.onOpenGuide(l.guideId)}>
        Start reading <ArrowRight size={14} aria-hidden />
      </button>
    );
    secondary = (
      <button className="btn-secondary" onClick={() => scrollToBlock("practise")}>
        Already read it
      </button>
    );
  } else if (learn.length > 0) {
    const t = learn[0];
    kicker = "Learn";
    title = t.title;
    sub = `${t.minutes} min of reading, then the problems that use it.`;
    primary = (
      <button
        className="btn-primary today-cta"
        onClick={() => (t.guideId ? actions.onOpenGuide(t.guideId) : t.topicId ? actions.onOpenTopic(t.topicId) : scrollToBlock("learn"))}
      >
        Start reading <ArrowRight size={14} aria-hidden />
      </button>
    );
  } else if (newProblems.length > 0) {
    const p = newProblems[0];
    kicker = "Practise";
    title = `Solve ${p.title}`;
    sub = `${p.patternTitle ? `${p.patternTitle} · ` : ""}${p.difficulty}. ${p.patternTitle ? "" : "Name the pattern before you code. "}Set a 25 minute timer.`;
    primary = (
      <a className="btn-primary today-cta" href={p.url} target="_blank" rel="noreferrer">
        Open on LeetCode <ArrowRight size={14} aria-hidden />
      </a>
    );
    secondary = <LogAttemptButton p={p} tags={tags} onLogged={refresh} label="Log it" />;
  } else if (practiceTasks.length > 0) {
    const t = practiceTasks[0];
    kicker = "Practise";
    title = t.title;
    sub = `${t.minutes} min, timed.`;
    primary = (
      <button className="btn-primary today-cta" onClick={() => scrollToBlock("practise")}>
        Go to practice <ArrowRight size={14} aria-hidden />
      </button>
    );
  } else if (today.day?.ahead) {
    const a = today.day.ahead;
    kicker = "Today is done";
    title = `Get ahead: ${a.label}, ${a.title}`;
    sub = `${a.left} item${a.left === 1 ? "" : "s"} on that day. Anything you finish now is done when the day comes; or stop here, you are on track.`;
    primary = (
      <button className="btn-primary today-cta" onClick={() => actions.onNavigate({ name: "plan" })}>
        Open {a.label} in the plan <ArrowRight size={14} aria-hidden />
      </button>
    );
  } else {
    kicker = "Session done";
    title = "Today's plan is done";
    sub = "Wrap up: write down what went wrong, so the next mock doesn't repeat it.";
    primary = (
      <button className="btn-primary today-cta" onClick={() => actions.onNavigate({ name: "mistakes" })}>
        Open the mistake journal <ArrowRight size={14} aria-hidden />
      </button>
    );
  }

  const done = kicker === "Session done";
  return (
    <section className="card today-continue has-sheet" aria-labelledby="today-continue-title">
      <SurveySheet seed={sheet.seed} lift={sheet.lift} hills={sheet.hills} mark={done ? 1 : sheet.mark} summit={done} />
      <div className="today-kicker">
        {kicker}
        <span className="today-meta">
          {day(today.date)} · Week {today.week}
          {today.day ? `, day ${today.day.day}` : ""} · <Clock size={12} aria-hidden /> {today.minutes} min today
          {today.isBuffer ? " · catch-up day" : ""}
        </span>
      </div>
      <h1 id="today-continue-title" className="today-title">
        {title}
      </h1>
      <p className="today-sub">{sub}</p>
      {progress !== null && (
        <div className="today-progress" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100} aria-label="Reading progress">
          <span style={{ width: `${progress}%` }} />
        </div>
      )}
      <div className="today-actions">
        {primary}
        {secondary}
      </div>
    </section>
  );
}

function BlockSection({ id, minutes, done, children, empty, seed, skipped = false }: { id: BlockId; minutes: number; done: boolean; children?: React.ReactNode; empty: string; seed: string; skipped?: boolean }) {
  const Icon = BLOCK_ICON[id];
  return (
    <motion.section layout="position" id={`block-${id}`} className="card today-block" data-done={done} aria-labelledby={`block-${id}-title`}>
      <header className="today-block-head">
        <Icon size={15} aria-hidden className="today-block-icon" />
        <h2 id={`block-${id}-title`}>{BLOCK_LABEL[id]}</h2>
        <span className="today-block-min">{done ? (skipped ? "" : "Done") : minutes ? `${minutes} min` : ""}</span>
      </header>
      {done ? (
        <>
          <p className="today-empty">{empty}</p>
          <SurveySheet variant="rest" seed={`${id}:${seed}`} />
        </>
      ) : (
        children
      )}
    </motion.section>
  );
}

function Rows({ children }: { children: React.ReactNode }) {
  return (
    <ul className="prep-list">
      <AnimatePresence initial={false}>{children}</AnimatePresence>
    </ul>
  );
}

/** Home: today's study session in the order a visit runs. Warm up, learn, practise, wrap up. */
export const TodayView: React.FC<TodayViewProps> = (actions) => {
  const [plan, setPlan] = useState<PrepPlanResponse | null>(null);
  const [today, setToday] = useState<PrepToday | null>(null);
  const [week, setWeek] = useState<PrepWeek | null>(null);
  const [tags, setTags] = useState<MistakeTag[]>([]);
  const [reviewDue, setReviewDue] = useState(0);
  const [short, setShort] = useState(false);
  const [lastRead, setLastRead] = useState<LastRead | null>(null);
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

  const parts = useMemo(() => {
    const cards = today?.cards ?? [];
    const warmProblems = cards.find((c) => c.kind === "resolve")?.problems ?? [];
    const resolveCard = cards.find((c) => c.kind === "resolve");
    const warmWaiting = resolveCard?.waiting ? { n: resolveCard.waiting, clearsOn: resolveCard.clearsOn ?? null } : null;
    const newProblems = cards.find((c) => c.kind === "dsa")?.problems ?? [];
    const lessons = cards.find((c) => c.kind === "dsa")?.lessons ?? [];
    const newReason = cards.find((c) => c.kind === "dsa")?.reason ?? "";
    const tasks = (cards.find((c) => c.kind === "tasks")?.tasks ?? []) as TodayTask[];
    const learn = tasks.filter((t) => !PRACTICE_KINDS.has(t.kind));
    const practiceTasks = tasks.filter((t) => PRACTICE_KINDS.has(t.kind));
    const todayDay = today?.day?.day ?? 0;
    const upNext = (week?.days ?? [])
      .filter((d) => d.day > todayDay && !d.catchUp && d.left > 0)
      .slice(0, 2)
      .map((d) => ({ label: d.label, title: d.title, left: d.left, minutes: d.minutes }));
    return { warmProblems, warmWaiting, newProblems, newReason, lessons, learn, practiceTasks, upNext };
  }, [today, week]);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!plan) return <div className="learn-home"><div className="learn-loading">Loading today…</div></div>;

  if (!plan.plan) {
    return (
      <div className="learn-home today">
        <section className="card today-continue has-sheet">
          <SurveySheet seed="blank-sheet" lift={0} hills={0} mark={null} levels={7} />
          <div className="today-kicker">Welcome</div>
          <h1 className="today-title">Set up your plan first</h1>
          <p className="today-sub">Pick a start date and your hours a week. Today's session is built from it.</p>
          <div className="today-actions">
            <button className="btn-primary today-cta" onClick={() => actions.onNavigate({ name: "plan" })}>
              Set up the plan <ArrowRight size={14} aria-hidden />
            </button>
          </div>
        </section>
      </div>
    );
  }
  if (!today) return <div className="learn-home"><div className="learn-loading">Loading today…</div></div>;

  const { warmProblems, warmWaiting, newProblems, newReason, lessons, learn, practiceTasks, upNext } = parts;
  const warmMin = warmProblems.length * 20 + (reviewDue > 0 ? 10 : 0);
  const learnMin = [...learn, ...lessons].reduce((s, t) => s + t.minutes, 0);
  const practiseMin = newProblems.length * 25 + practiceTasks.reduce((s, t) => s + t.minutes, 0);
  const blocks: Array<{ id: BlockId; minutes: number; done: boolean }> = [
    { id: "warm", minutes: warmMin, done: warmProblems.length === 0 && reviewDue === 0 },
    { id: "learn", minutes: learnMin, done: learn.length === 0 && lessons.length === 0 },
    { id: "practise", minutes: practiseMin, done: newProblems.length === 0 && practiceTasks.length === 0 },
    { id: "wrap", minutes: 10, done: false },
  ];
  const now = blocks.find((b) => !b.done)?.id ?? "wrap";
  const r = today.readiness;
  const done = today.state === "finished" && !today.unfinished?.items;
  const wp = today.weekProgress;
  const todayIdx = (new Date(`${today.date}T12:00:00`).getDay() + 6) % 7;
  const bufferIdx = ((plan.defaults.bufferWeekday ?? 4) + 7) % 7;
  // The sheet for today: same seed all day, terrain rises with readiness, one hill per streak day,
  // one hill per study day this week, and the accent line sits at this week's task progress.
  const sheet = {
    seed: `${plan.plan.startDate}:${today.date}`,
    lift: (r.dsa.readiness + r.lld.readiness + r.hld.readiness) / 300,
    hills: today.rhythm?.thisWeek ?? 0,
    mark: wp && wp.tasksTotal ? wp.tasksDone / wp.tasksTotal : 0,
  };

  return (
    <div className="learn-home today">
      <div className="today-grid">
        <div className="today-main">
          {today.state === "active" && today.pace?.checkin && <CheckinCard pace={today.pace} onChanged={refresh} />}
          {today.state === "active" && today.welcomeBack && (
            <WelcomeBackCard wb={today.welcomeBack} onReview={() => actions.onNavigate({ name: "review" })}>
              {today.welcomeBack.problem && (
                <Rows>
                  <ProblemRow p={today.welcomeBack.problem} tags={tags} onLogged={refresh} note="One you solved before: a warm start" />
                </Rows>
              )}
            </WelcomeBackCard>
          )}
          {today.state === "active" ? (
            <ContinueCard
              today={today}
              lastRead={lastRead}
              warmProblems={warmProblems}
              reviewDue={reviewDue}
              learn={learn}
              lessons={lessons}
              newProblems={newProblems}
              practiceTasks={practiceTasks}
              tags={tags}
              refresh={refresh}
              actions={actions}
              sheet={sheet}
            />
          ) : (
            <section className="card today-continue has-sheet">
              <SurveySheet seed={`${today.state}:${today.date}`} lift={done ? 1 : 0.1} hills={done ? 7 : 0} mark={null} summit={done} tilt={today.state === "paused" ? 1.1 : 0} />
              <div className="today-kicker">{today.state === "not_started" ? "Coming up" : today.state === "paused" ? "On a break" : "Plan finished"}</div>
              <h1 className="today-title">
                {today.state === "not_started"
                  ? `Your plan starts ${day(today.startsOn)}`
                  : today.state === "paused"
                  ? `Paused since ${day(today.pausedOn)}`
                  : today.unfinished?.items
                  ? `Your plan's last day has passed, with ${today.unfinished.items} item${today.unfinished.items === 1 ? "" : "s"} still open`
                  : "Your plan is done"}
              </h1>
              <p className="today-sub">
                {today.state === "not_started"
                  ? "Look over week 1 on the Plan tab, or read a primer early."
                  : today.state === "paused"
                  ? `You are in week ${today.week}. Nothing is planned and nothing falls behind until you resume; the plan's dates move by the weeks you were away.`
                  : today.unfinished?.items
                  ? `Still open: ${openWork(today.unfinished)}. Take more time and the plan picks up at the first week with open work; everything you finished stays done.`
                  : "Keep re-solving what comes due, and run a last mock before the real loop."}
              </p>
              {today.state === "finished" && Boolean(today.unfinished?.titles.length) && (
                <ul className="today-open">
                  {today.unfinished!.titles.map((t) => (
                    <li key={t}>{t}</li>
                  ))}
                  {today.unfinished!.tasks > today.unfinished!.titles.length && <li>and {today.unfinished!.tasks - today.unfinished!.titles.length} more tasks</li>}
                </ul>
              )}
              <div className="today-actions">
                {today.state === "paused" && (
                  <button className="btn-primary today-cta" onClick={() => void prepApi.resume().then(refresh, () => undefined)}>
                    Resume the plan <ArrowRight size={14} aria-hidden />
                  </button>
                )}
                {today.state === "finished" && today.unfinished?.newEndDate && (
                  <button className="btn-primary today-cta" onClick={() => void prepApi.replan().then(refresh, (e) => toast.error((e as Error).message))}>
                    Take until {day(today.unfinished.newEndDate)} <ArrowRight size={14} aria-hidden />
                  </button>
                )}
                {today.state === "not_started" && (
                  <button
                    className="btn-primary today-cta"
                    onClick={() => void prepApi.savePlan({ startDate: todayIso() }).then(refresh, () => undefined)}
                  >
                    Start today instead <ArrowRight size={14} aria-hidden />
                  </button>
                )}
                <button
                  className={today.state === "finished" && !today.unfinished?.items ? "btn-primary today-cta" : "btn-secondary today-cta"}
                  onClick={() => actions.onNavigate(today.state === "finished" ? { name: "practice" } : { name: "plan" })}
                >
                  {today.state === "not_started" ? "See week 1" : today.state === "paused" ? "See the plan" : "Go to practice"} <ArrowRight size={14} aria-hidden />
                </button>
              </div>
            </section>
          )}

          {today.state === "not_started" && week && (
            <section className="today-block" aria-labelledby="warmup-title">
              <h2 id="warmup-title" className="prep-h2">
                Warm up before the start
              </h2>
              <p className="today-note">Week 1's reading and baseline checks. Anything you finish now counts when the plan starts.</p>
              <Rows>
                {week.tasks
                  .filter((t) => !t.done)
                  .slice(0, 6)
                  .map((t) => (
                    <TaskRow key={t.id} t={t} onChanged={refresh} actions={actions} />
                  ))}
              </Rows>
            </section>
          )}

          {today.state === "active" && today.day && (
            <section className="today-day" aria-label="Today's day of the plan">
              <div className="today-day-kicker">
                {today.day.catchUp ? "Catch-up day" : `Day ${today.day.day} of week ${today.day.week}`}
                {today.day.level && (
                  <span className="plan-level" data-level={today.day.level}>
                    {today.day.level === "warmup" ? "Warm-up" : today.day.level === "core" ? "Core" : "Stretch"}
                  </span>
                )}
              </div>
              <h2 className="today-day-title">{today.day.title}</h2>
              {today.day.note && <p className="today-day-note">{today.day.note}</p>}
              {today.day.carried > 0 && (
                <p className="today-day-carry">
                  {today.day.carriedShown > 0
                    ? `${today.day.carriedShown} item${today.day.carriedShown === 1 ? "" : "s"} from earlier days ${today.day.carriedShown === 1 ? "is" : "are"} in today's list. `
                    : ""}
                  {today.day.carried > today.day.carriedShown
                    ? `${today.day.carried - today.day.carriedShown} more wait${today.day.carried - today.day.carriedShown === 1 ? "s" : ""} for the next free time or the catch-up day; nothing is lost.`
                    : ""}
                </p>
              )}
            </section>
          )}

          {today.state === "active" && (
            <>
              <ShortDayToggle short={short} onToggle={() => setShort((v) => !v)} />
              <nav className="today-blocks" aria-label="Session blocks">
                {blocks.map((b) => {
                  const Icon = BLOCK_ICON[b.id];
                  return (
                    <button key={b.id} className="today-blk" data-done={b.done} data-now={b.id === now} onClick={() => scrollToBlock(b.id)}>
                      <span className="today-blk-name">
                        {b.done && !today.short ? <CheckCircle2 size={14} aria-hidden /> : <Icon size={14} aria-hidden />} {BLOCK_LABEL[b.id]}
                      </span>
                      <span className="today-blk-sub">{b.done ? (today.short ? "Not today" : "Done") : b.id === now ? `${b.minutes} min · now` : `${b.minutes} min`}</span>
                    </button>
                  );
                })}
              </nav>

              <BlockSection id="warm" seed={today.date} skipped={today.short} minutes={warmMin} done={blocks[0].done} empty={today.short ? "Not in the 20-minute version." : "Nothing due. Your earlier work is holding."}>
                <Rows>
                  {warmProblems.map((p) => (
                    <ProblemRow key={p.id} p={p} tags={tags} onLogged={refresh} note="Re-solve from a blank editor" />
                  ))}
                </Rows>
                {warmWaiting && (
                  <p className="today-note">
                    Two re-solves a day keeps this short. {warmWaiting.n} more {warmWaiting.n === 1 ? "waits" : "wait"} their turn
                    {warmWaiting.clearsOn ? ` and will be through by ${day(warmWaiting.clearsOn)}` : ""}.
                  </p>
                )}
                {reviewDue > 0 && (
                  <div className="today-inline">
                    <RefreshCw size={14} aria-hidden />
                    <span>
                      {reviewDue} review card{reviewDue === 1 ? "" : "s"} due from finished chapters
                    </span>
                    <button className="btn-secondary prep-log-btn" onClick={() => actions.onNavigate({ name: "review" })}>
                      Review
                    </button>
                  </div>
                )}
              </BlockSection>

              <BlockSection id="learn" seed={today.date} skipped={today.short} minutes={learnMin} done={blocks[1].done} empty={today.short ? "Not in the 20-minute version." : "Reading for today is done."}>
                {lessons.map((l) => (
                  <div key={l.guideId} className="today-inline today-lesson">
                    <BookOpen size={14} aria-hidden />
                    <span>
                      <strong>{l.title}</strong> · {l.minutes} min. Read it before the first problem of this pattern.
                    </span>
                    <button className="btn-secondary prep-log-btn" onClick={() => actions.onOpenGuide(l.guideId)}>
                      Read
                    </button>
                  </div>
                ))}
                <Rows>
                  {learn.map((t) => (
                    <TaskRow key={t.id} t={t} onChanged={refresh} actions={actions} />
                  ))}
                </Rows>
              </BlockSection>

              <BlockSection id="practise" seed={today.date} skipped={today.short} minutes={practiseMin} done={blocks[2].done} empty={today.short ? "Not in the 20-minute version." : "Practice for today is done."}>
                {newProblems.length > 0 && <p className="today-note">{newReason}</p>}
                <Rows>
                  {newProblems.map((p) => (
                    <ProblemRow key={p.id} p={p} tags={tags} onLogged={refresh} note={p.why ?? undefined} />
                  ))}
                  {practiceTasks.map((t) => (
                    <TaskRow key={t.id} t={t} onChanged={refresh} actions={actions} />
                  ))}
                </Rows>
                {lessons.length === 0 && newProblems.some((p) => p.primerId) && (
                  <p className="today-note">
                    Stuck on the idea?{" "}
                    <button className="link-btn" onClick={() => actions.onOpenGuide(newProblems.find((p) => p.primerId)!.primerId!)}>
                      Read the {newProblems.find((p) => p.primerId)!.patternTitle} primer
                    </button>
                  </p>
                )}
              </BlockSection>

              <BlockSection id="wrap" seed={today.date} minutes={10} done={false} empty="">
                <TodayHighlights onOpenGuide={actions.onOpenGuide} />
                <ul className="today-wrap">
                  <li>
                    <span>Write down the main mistake from any attempt that went wrong.</span>
                    <button className="btn-secondary prep-log-btn" onClick={() => actions.onNavigate({ name: "mistakes" })}>
                      Journal
                    </button>
                  </li>
                  <li>
                    <span>One line in your notes: what you would tell yourself tomorrow.</span>
                    {today.day ? (
                      <NotesSheetButton
                        kind="day"
                        sourceId={`w${today.day.week}d${today.day.day}`}
                        sourceTitle={`Week ${today.day.week}, day ${today.day.day}: ${today.day.title}`}
                        label="Note"
                        startOpen
                        emptyHint="What clicked today, and what to tell yourself tomorrow."
                      />
                    ) : (
                      <button className="btn-secondary prep-log-btn" onClick={() => actions.onNavigate({ name: "notes" })}>
                        Notes
                      </button>
                    )}
                  </li>
                  <li>
                    <span>Five-minute pattern drill, if you have energy left.</span>
                    <button className="btn-secondary prep-log-btn" onClick={() => actions.onNavigate({ name: "patternDrill" })}>
                      <Dumbbell size={13} aria-hidden /> Drill
                    </button>
                  </li>
                </ul>
              </BlockSection>
            </>
          )}
        </div>

        <aside className="today-rail" aria-label="This week at a glance">
          <section className="card today-side">
            <div className="today-side-head">
              <span>
                <CalendarDays size={13} aria-hidden /> Week {Math.min(today.plan.weeks, Math.max(1, today.week))} of {today.plan.weeks}
              </span>
              <button className="link-btn" onClick={() => actions.onNavigate({ name: "plan" })}>
                Plan
              </button>
            </div>
            <div className="today-week" aria-hidden>
              {(wp?.days ?? WEEKDAYS.map((d, i) => ({ day: i + 1, label: d, state: "upcoming" as const, left: 0, total: 0, catchUp: i === bufferIdx }))).map((d, i) => (
                <span
                  key={d.day}
                  data-past={d.state === "done"}
                  data-behind={d.state === "behind"}
                  data-today={today.state === "active" && (wp?.days ? d.state === "today" : i === todayIdx)}
                  data-buffer={d.catchUp}
                >
                  {d.label.startsWith("Day") ? d.day : d.label[0]}
                  <i />
                </span>
              ))}
            </div>
            {wp && (
              <p className="today-side-line">
                {wp.itemsTotal !== undefined ? `${wp.itemsDone} of ${wp.itemsTotal} done this week` : `${wp.tasksDone} of ${wp.tasksTotal} tasks · ${wp.dsaDone} of ${wp.dsaTarget} new problems`}
              </p>
            )}
            <p className="today-side-line">
              {wp?.days?.find((d) => d.catchUp)
                ? `${WEEKDAYS_LONG[WEEKDAYS.indexOf(wp.days.find((d) => d.catchUp)!.label)] ?? "One day"} is the catch-up day (dashed). Amber means work carried over.`
                : `${WEEKDAYS_LONG[bufferIdx]} is a catch-up day (dashed).`}
            </p>
          </section>

          <section className="card today-side">
            <div className="today-side-head">
              <span>Readiness</span>
            </div>
            {(["dsa", "lld", "hld"] as const).map((k) => (
              <div key={k} className="today-meter">
                <span>{k.toUpperCase()}</span>
                <div className="today-progress" aria-hidden>
                  <span style={{ width: `${Math.min(100, r[k].readiness)}%` }} />
                </div>
                <span className="today-meter-num">{r[k].readiness}%</span>
              </div>
            ))}
            {paceLine(today.pace) && <p className="today-side-line">{paceLine(today.pace)}</p>}
          </section>

          {today.rhythm && <RhythmCard rhythm={today.rhythm} />}

          {upNext.length > 0 && (
            <section className="card today-side">
              <div className="today-side-head">
                <span>Later this week</span>
              </div>
              <ul className="today-next">
                {upNext.map((d) => (
                  <li key={d.label}>
                    <span className="prep-task-track">{d.label}</span>
                    {d.title}
                    <span className="today-side-dim">
                      {" "}
                      · {d.left} item{d.left === 1 ? "" : "s"}, about {d.minutes} min
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
          <PlanSettingsPanel
            plan={{ ...plan.plan, pausedOn: today.state === "paused" ? today.pausedOn ?? null : plan.plan.pausedOn }}
            onChanged={refresh}
            onEdit={() => actions.onNavigate({ name: "plan", edit: true })}
            lastChange={today.pace?.lastChange ?? null}
          />
        </aside>
      </div>
    </div>
  );
};
