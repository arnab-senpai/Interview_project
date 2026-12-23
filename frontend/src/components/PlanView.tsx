import type { Route } from "../router";
import React, { useCallback, useEffect, useState } from "react";
import { Check, ChevronLeft, ChevronRight } from "lucide-react";
import { prepApi, type MistakeTag, type PrepDay, type PrepDsa, type PrepPlanResponse, type PrepWeek, type PrepWeekSummary } from "../api/prep";
import { CoveredSoFar } from "./CoveredSoFar";
import { paceLine } from "./PaceCards";
import { PlanActions, PlanFacts } from "./PlanControls";
import { PlanSetup } from "./PlanSetup";
import { PRACTICE_KINDS, ProblemRow, TaskRow, longDay, lowerFirst, taskAction, todayIso, weekdayName, type TaskActions } from "./PrepParts";

interface PlanViewProps {
  /** Open a chapter or design of this app that a task points at. */
  onOpenTopic: (topicId: string) => void;
  /** Open a primer, LLD chapter or LLD problem page. */
  onOpenGuide: (guideId: string) => void;
  onOpenDesign: (designId: string) => void;
  onNavigate: (r: Route) => void;
  /** Open straight into the plan editor (/plan/edit, linked from Today and the profile). */
  startEditing?: boolean;
}

/** The plan's weeks by name, under their phase. On phones this is one menu with arrows beside it. */
function Weeks({ weeks, cur, shown, onPick }: { weeks: PrepWeekSummary[]; cur: number; shown: number; onPick: (n: number) => void }) {
  const phases: Array<{ name: string; weeks: PrepWeekSummary[] }> = [];
  for (const w of weeks) {
    if (phases[phases.length - 1]?.name !== w.phase) phases.push({ name: w.phase, weeks: [] });
    phases[phases.length - 1].weeks.push(w);
  }
  return (
    <>
      <nav className="plan-weeks" aria-labelledby="plan-weeks-title">
        <h2 id="plan-weeks-title">Your {weeks.length} weeks</h2>
        {phases.map((p) => (
          <React.Fragment key={`${p.name}-${p.weeks[0].week}`}>
            <h3>{p.name}</h3>
            <ol start={p.weeks[0].week}>
              {p.weeks.map((w) => {
                const finished = Boolean(w.total) && w.done === w.total;
                return (
                  <li key={w.week}>
                    <button aria-current={w.week === shown ? "true" : undefined} onClick={() => onPick(w.week)}>
                      <span>{w.week}</span>
                      <span>
                        {w.focus}
                        {(w.week === cur || finished) && <small>{finished ? "Done" : "This week"}</small>}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ol>
          </React.Fragment>
        ))}
      </nav>
      <div className="plan-weekpick">
        <button className="icon-btn" onClick={() => onPick(shown - 1)} disabled={shown <= 1} aria-label="Previous week">
          <ChevronLeft size={18} />
        </button>
        <select aria-label="Week" value={shown} onChange={(e) => onPick(Number(e.target.value))}>
          {phases.map((p) => (
            <optgroup key={`${p.name}-${p.weeks[0].week}`} label={p.name}>
              {p.weeks.map((w) => (
                <option key={w.week} value={w.week}>
                  {w.week}. {w.focus}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
        <button className="icon-btn" onClick={() => onPick(shown + 1)} disabled={shown >= weeks.length} aria-label="Next week">
          <ChevronRight size={18} />
        </button>
      </div>
    </>
  );
}

/** What to say about a day with no work on it. */
function emptyDay(d: PrepDay, waiting: number): string {
  if (d.off) return "Before your plan starts";
  if (d.catchUp) return waiting > 0 ? `Free, to catch up. ${waiting} item${waiting === 1 ? "" : "s"} waiting` : "Free, to catch up";
  if (d.rest) return "Rest";
  if (!d.studyMinutes) return "You keep this day free";
  return d.mock ? d.title : "Nothing new. Re-solve what comes due, or get ahead";
}

/** One day of the week as a row: what to learn, what to practise, and the time. It opens to the full list. */
function DayRow({ d, waiting, tags, refresh, actions }: { d: PrepDay; waiting: number; tags: MistakeTag[]; refresh: () => void; actions: TaskActions }) {
  const [open, setOpen] = useState(false);
  const bodyId = `plan-day-${d.day}-body`;
  const learn: React.ReactNode[] = d.lessons.map((l) => <Item key={l.guideId} title={l.title} go={() => actions.onOpenGuide(l.guideId)} />);
  const practise: React.ReactNode[] = [];
  for (const i of d.items) {
    if (i.type === "problem") practise.push(<Item key={i.id} title={i.title} done={i.done} href={i.url} />);
    else {
      const cell = PRACTICE_KINDS.has(i.kind) ? practise : learn;
      cell.push(<Item key={i.id} title={i.label ?? i.title} done={i.done} go={taskAction(i, actions)?.go} />);
    }
  }
  const today = d.state === "today";
  const work = d.items.length > 0 || d.lessons.length > 0;
  const finished = d.state === "done" || (today && d.total > 0 && d.left === 0);
  const state = finished ? "Done" : d.state === "behind" || (today && d.left < d.total) ? `${d.left} left` : "Details";
  return (
    <li className="plan-row" data-state={d.state}>
      <h2>
        {today ? "Today" : weekdayName(d.startDate)}
        <span>{new Date(`${d.startDate}T12:00:00`).toLocaleDateString(undefined, { day: "numeric", month: "short" })}</span>
      </h2>
      {work ? (
        <>
          <div className="plan-cell" data-empty={!learn.length}>
            <span className="plan-cell-name">Learn</span>
            {learn.length > 0 && <ul>{learn}</ul>}
          </div>
          <div className="plan-cell" data-empty={!practise.length}>
            <span className="plan-cell-name">Practise</span>
            {practise.length > 0 && <ul>{practise}</ul>}
          </div>
        </>
      ) : (
        <p className="plan-free">{emptyDay(d, waiting)}</p>
      )}
      <span className="plan-min">{d.minutes > 0 ? `${d.minutes} min` : ""}</span>
      <div className="plan-row-actions">
        {today && !finished && (
          <button className="btn-primary" onClick={() => actions.onNavigate({ name: "today" })}>
            Start
          </button>
        )}
        {work && (
          <button className="link-btn" aria-expanded={open} aria-controls={bodyId} aria-label={`${open ? "Hide" : "Show"} the details of ${longDay(d.startDate)}`} onClick={() => setOpen((v) => !v)}>
            {open ? "Hide" : state}
          </button>
        )}
      </div>
      {open && (
        <div id={bodyId} className="plan-row-body">
          {d.note && <p className="day-note">{d.note}</p>}
          <ul className="work-list">
            {d.items.map((i) =>
              i.type === "task" ? (
                <TaskRow key={i.id} t={i} onChanged={refresh} actions={actions} />
              ) : (
                <ProblemRow key={i.id} p={i} tags={tags} onLogged={refresh} minutes={25} />
              ),
            )}
          </ul>
        </div>
      )}
    </li>
  );
}

function Item({ title, done = false, go, href }: { title: string; done?: boolean; go?: () => void; href?: string }) {
  const text = (
    <>
      {title}
      {done && <Check size={14} aria-label="done" />}
    </>
  );
  return (
    <li data-done={done}>
      {href ? (
        <a href={href} target="_blank" rel="noreferrer">
          {text}
        </a>
      ) : go ? (
        <button onClick={go}>{text}</button>
      ) : (
        text
      )}
    </li>
  );
}

/** A week as a table of its days. */
function WeekTable({ week, tags, refresh, actions }: { week: PrepWeek; tags: MistakeTag[]; refresh: () => void; actions: TaskActions }) {
  const today = week.days.find((d) => d.state === "today");
  const waiting = week.days
    .filter((d) => !d.catchUp && (d.state === "behind" || (today && d.day < today.day)))
    .reduce((s, d) => s + d.left, 0);
  const catchDay = week.days.find((d) => d.catchUp);
  return (
    <>
      <div className="plan-head" aria-hidden>
        <span>Day</span>
        <span>Learn</span>
        <span>Practise</span>
        <span>Time</span>
      </div>
      <ol className="plan-rows">
        {week.days
          .filter((d) => !d.off)
          .map((d) => (
            <DayRow key={`${week.week}-${d.day}`} d={d} waiting={waiting} tags={tags} refresh={refresh} actions={actions} />
          ))}
      </ol>
      <p className="day-note">
        Miss a day and its work moves to the next one.{catchDay ? ` ${weekdayName(catchDay.startDate)} stays free, so nothing piles up.` : ""}
      </p>
      {week.extras.length > 0 && (
        <details className="plan-extras">
          <summary>{week.extras.length} more problems on this week's patterns, if you want them</summary>
          <ul className="work-list">
            {week.extras.map((p) => (
              <ProblemRow key={p.id} p={p} tags={tags} onLogged={refresh} />
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

/** The plan: its weeks by name, and the chosen week as a table of days. */
export const PlanView: React.FC<PlanViewProps> = ({ onOpenTopic, onOpenGuide, onOpenDesign, onNavigate, startEditing = false }) => {
  const [plan, setPlan] = useState<PrepPlanResponse | null>(null);
  const [week, setWeek] = useState<PrepWeek | null>(null);
  const [weekN, setWeekN] = useState<number | null>(null);
  const [dsa, setDsa] = useState<PrepDsa | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditingState] = useState(startEditing);
  // Leaving the editor also leaves /plan/edit, so Back and refresh land on the plan.
  const setEditing = (on: boolean) => {
    setEditingState(on);
    if (!on && startEditing) onNavigate({ name: "plan" });
  };

  const load = useCallback(async () => {
    try {
      const p = await prepApi.plan();
      setPlan(p);
      if (!p.plan) return;
      setDsa(await prepApi.dsa());
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const cur = plan?.currentWeek ?? 0;
  const lastWeek = plan?.weeks.length || 12;
  const shown = Math.min(lastWeek, weekN ?? Math.max(1, cur));

  const loadWeek = useCallback(() => {
    if (!plan?.plan) return;
    prepApi.week(shown).then(setWeek, (e) => setError((e as Error).message));
  }, [plan, shown]);

  useEffect(() => {
    loadWeek();
  }, [loadWeek]);

  const refresh = () => {
    void load();
  };

  if (error) return <div className="learn-home plan-page"><p className="prep-error">{error}</p></div>;
  if (!plan) return <div className="learn-home plan-page"><div className="learn-loading">Loading your plan…</div></div>;
  if (!plan.plan)
    return (
      <div className="learn-home plan-page">
        <PlanSetup defaults={plan.defaults} timelines={plan.timelines} targetLevels={plan.levels} onSaved={() => refresh()} />
      </div>
    );

  if (editing)
    return (
      <div className="learn-home plan-page">
        <PlanSetup
          defaults={plan.defaults}
          timelines={plan.timelines} targetLevels={plan.levels}
          current={plan.plan}
          onSaved={() => {
            setEditing(false);
            setWeekN(null);
            refresh();
          }}
          onCancel={() => setEditing(false)}
        />
      </div>
    );

  const startNow = async () => {
    try {
      await prepApi.savePlan({ startDate: todayIso() });
      setWeekN(null);
      refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const tags = dsa?.mistakeTags ?? [];
  const actions = { onOpenTopic, onOpenGuide, onOpenDesign, onNavigate };

  const summary = plan.weeks.find((w) => w.week === shown);
  const ready = week && week.week === shown ? week : null;
  const total = summary?.total ?? 0;

  return (
    <div className="learn-home plan-page">
      <div className="plan-grid">
        <Weeks weeks={plan.weeks} cur={cur} shown={shown} onPick={setWeekN} />
        <div className="plan-main">
          <header className="plan-title">
            <div>
              <h1 className="page-title">
                Week {shown}: {lowerFirst(summary?.focus ?? "")}
              </h1>
              <p className="page-sub">
                {summary?.startDate && summary.endDate ? `${longDay(summary.startDate < plan.plan.startDate ? plan.plan.startDate : summary.startDate, false)} to ${longDay(summary.endDate, false)}` : ""}
                {summary?.also ? `, with ${lowerFirst(summary.also)}` : ""}. {summary?.done ?? 0} of {total} done.
              </p>
            </div>
            <PlanActions
              plan={plan.plan}
              onChanged={() => {
                setWeekN(null);
                refresh();
              }}
              onEdit={() => setEditing(true)}
              lastChange={plan.pace?.lastChange ?? null}
            />
          </header>
          {cur === 0 && (
            <p className="day-note">
              Your plan starts on {longDay(plan.plan.startDate)}.{" "}
              <button className="link-btn" onClick={() => void startNow()}>
                Start today instead
              </button>
            </p>
          )}
          {ready ? <WeekTable week={ready} tags={tags} refresh={refresh} actions={actions} /> : <div className="learn-loading">Loading week {shown}…</div>}
          <div className="plan-foot">
            {plan.readiness && (
              <CoveredSoFar readiness={plan.readiness} line={paceLine(plan.pace)}>
                <p className="day-note">
                  Readiness: DSA {plan.readiness.dsa.readiness}%, low-level design {plan.readiness.lld.readiness}%, system design {plan.readiness.hld.readiness}%. That is how much you have covered, times how well recent work went.
                </p>
              </CoveredSoFar>
            )}
            <PlanFacts plan={plan.plan} />
          </div>
        </div>
      </div>
    </div>
  );
};
