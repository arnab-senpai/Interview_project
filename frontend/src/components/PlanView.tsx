import type { Route } from "../router";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { Tooltip } from "@base-ui/react/tooltip";
import { Check, ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";
import {
  prepApi,
  type MistakeTag,
  type PrepDay,
  type PrepDsa,
  type PrepPlanResponse,
  type PrepWeek,
  type PrepWeekSummary,
} from "../api/prep";
import { paceLine } from "./PaceCards";
import { PlanSettingsPanel } from "./PlanSettingsPanel";
import { PlanSetup } from "./PlanSetup";
import { ProblemRow, TRACK_LABEL, TaskRow, day, todayIso, type TaskActions } from "./PrepParts";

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

const LEVEL_LABEL = { warmup: "Warm-up", core: "Core", stretch: "Stretch" } as const;
const WEEKDAY_LONG: Record<string, string> = {
  Mon: "Monday",
  Tue: "Tuesday",
  Wed: "Wednesday",
  Thu: "Thursday",
  Fri: "Friday",
  Sat: "Saturday",
  Sun: "Sunday",
};
const TILE_COLUMNS = 6;

type TileState = "done" | "current" | "started" | "upcoming";

function tileState(w: PrepWeekSummary, cur: number): TileState {
  const total = w.total ?? 0;
  const done = w.done ?? 0;
  if (total > 0 && done >= total) return "done";
  if (w.week === cur) return "current";
  return done > 0 ? "started" : "upcoming";
}

/** The plan's weeks as small tiles: fill is how much of a week is done, a ring marks this week. Hover or focus a tile
 * for its title and dates; click to open it. Arrow keys move between tiles, as in a grid. */
function WeekTiles({ weeks, cur, shown, onPick, range }: { weeks: PrepWeekSummary[]; cur: number; shown: number; onPick: (n: number) => void; range: string }) {
  const refs = useRef<Array<HTMLButtonElement | null>>([]);
  const move = (e: React.KeyboardEvent, n: number) => {
    const step: Record<string, number> = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: TILE_COLUMNS, ArrowUp: -TILE_COLUMNS };
    let next: number | null = null;
    if (e.key in step) next = n + step[e.key];
    if (e.key === "Home") next = 1;
    if (e.key === "End") next = weeks.length;
    if (next === null || next < 1 || next > weeks.length) return;
    e.preventDefault();
    refs.current[next - 1]?.focus();
  };
  return (
    <section className="plan-side-block" aria-labelledby="plan-weeks-title">
      <div className="plan-weeks-head">
        <h2 id="plan-weeks-title">Weeks</h2>
        <span>{range}</span>
      </div>
      <Tooltip.Provider delay={150} closeDelay={60}>
        <div className="plan-tiles" role="group" aria-label="Weeks of the plan">
          {weeks.map((w) => {
            const state = tileState(w, cur);
            const total = w.total ?? 0;
            const done = w.done ?? 0;
            const pct = total ? Math.round((done / total) * 100) : 0;
            const dates = w.startDate && w.endDate ? `${day(w.startDate)} to ${day(w.endDate)}` : "";
            const label = `Week ${w.week}${w.short ? " (short)" : ""}, ${w.phase}: ${w.focus}. ${dates}. ${done} of ${total} done${w.week === cur ? ", this week" : ""}.`;
            return (
              <Tooltip.Root key={w.week}>
                <Tooltip.Trigger
                  render={
                    <button
                      ref={(el) => {
                        refs.current[w.week - 1] = el;
                      }}
                      className="plan-tile"
                      data-state={state}
                      data-current={w.week === cur}
                      aria-pressed={w.week === shown}
                      aria-label={label}
                      tabIndex={w.week === shown ? 0 : -1}
                      onClick={() => onPick(w.week)}
                      onKeyDown={(e) => move(e, w.week)}
                    />
                  }
                >
                  <span className="plan-tile-fill" style={{ height: `${pct}%` }} aria-hidden />
                  <span className="plan-tile-n" aria-hidden>
                    {state === "done" ? <Check size={13} strokeWidth={2.5} /> : w.week}
                  </span>
                </Tooltip.Trigger>
                <Tooltip.Portal>
                  <Tooltip.Positioner side="left" sideOffset={10} className="plan-tip-pos">
                    <Tooltip.Popup className="plan-tip">
                      <div className="plan-tip-kicker">
                        Week {w.week}
                        {w.short ? " (short)" : ""} · {w.phase}
                        {w.week === cur && <span className="plan-now">This week</span>}
                      </div>
                      <div className="plan-tip-title">{w.focus}</div>
                      <div className="plan-tip-meta">
                        {dates && <span>{dates}</span>}
                        <span>
                          {done} of {total} done
                        </span>
                      </div>
                      <div className="plan-tip-bar" aria-hidden>
                        <span style={{ width: `${pct}%` }} />
                      </div>
                    </Tooltip.Popup>
                  </Tooltip.Positioner>
                </Tooltip.Portal>
              </Tooltip.Root>
            );
          })}
        </div>
      </Tooltip.Provider>
      <p className="plan-tiles-legend">
        <span>
          <i data-k="fill" aria-hidden /> done so far
        </span>
        <span>
          <i data-k="ring" aria-hidden /> this week
        </span>
      </p>
    </section>
  );
}

const DAY_STATE_TEXT: Record<PrepDay["state"], string> = {
  done: "Done",
  today: "Today",
  behind: "Carries over",
  upcoming: "",
  catchup: "Catch-up",
  off: "Before start",
};

function dayDate(d: PrepDay): string {
  return d.startDate === d.endDate ? day(d.startDate) : `${day(d.startDate)} to ${day(d.endDate)}`;
}

/** One day of the week: its title, the teacher's note, and the tasks and problems to do, in order. */
function DayCard({ d, waiting, tags, refresh, actions, primers }: { d: PrepDay; waiting: number; tags: MistakeTag[]; refresh: () => void; actions: TaskActions; primers: Array<{ id: string; title: string }> }) {
  const [open, setOpen] = useState(d.state !== "done");
  useEffect(() => setOpen(d.state !== "done"), [d.state]);
  const name = WEEKDAY_LONG[d.label] ?? d.label;
  const done = d.total - d.left;
  const bodyId = `plan-day-${d.day}-body`;
  return (
    <section id={`plan-day-${d.day}`} className="plan-day" data-state={d.state} data-catchup={d.catchUp} aria-labelledby={`plan-day-${d.day}-title`}>
      <header className="plan-day-head">
        <button className="plan-day-toggle" aria-expanded={open} aria-controls={bodyId} onClick={() => setOpen((o) => !o)}>
          <span className="plan-day-when">
            <strong>{name}</strong> · {dayDate(d)}
          </span>
          <span className="plan-day-badges">
            {d.level && <span className="plan-level" data-level={d.level}>{LEVEL_LABEL[d.level]}</span>}
            {DAY_STATE_TEXT[d.state] && (
              <span className="plan-day-state" data-state={d.state}>
                {d.state === "behind" ? `${d.left} carr${d.left === 1 ? "ies" : "y"} over` : DAY_STATE_TEXT[d.state]}
              </span>
            )}
            <ChevronDown size={15} aria-hidden className="plan-day-chev" />
          </span>
        </button>
        <h3 id={`plan-day-${d.day}-title`} className="plan-day-title">
          {d.title}
        </h3>
        {d.total > 0 && (
          <div className="plan-day-meta">
            <span>
              {done} of {d.total} done
            </span>
            <span>about {d.minutes} min</span>
            <span className="plan-day-bar" aria-hidden>
              <span style={{ width: `${d.total ? (done / d.total) * 100 : 0}%` }} />
            </span>
          </div>
        )}
      </header>
      {open && (
        <div id={bodyId} className="plan-day-body">
          {d.note && <p className="plan-day-note">{d.note}</p>}
          {d.catchUp ? (
            <p className="plan-day-empty">
              {waiting > 0
                ? `${waiting} item${waiting === 1 ? "" : "s"} from earlier days ${waiting === 1 ? "is" : "are"} still open. On this day, Today lists ${waiting === 1 ? "it" : "them"} first.`
                : "Nothing new on this day. Finish anything that slipped, get ahead, or take the evening off."}
            </p>
          ) : d.off ? (
            <p className="plan-day-empty">Your plan starts later this week.</p>
          ) : d.rest ? (
            <p className="plan-day-empty">The last day is for rest. Re-solve only what comes due, if anything.</p>
          ) : d.items.length === 0 ? (
            <p className="plan-day-empty">Re-solves only: Today lists the problems that come due.</p>
          ) : (
            <ul className="prep-list">
              {d.items.map((i) =>
                i.type === "task" ? (
                  <TaskRow key={i.id} t={i} onChanged={refresh} actions={actions} />
                ) : (
                  <ProblemRow key={i.id} p={i} tags={tags} onLogged={refresh} />
                ),
              )}
            </ul>
          )}
          {primers.length > 0 && (
            <p className="plan-day-primers">
              New pattern{primers.length === 1 ? "" : "s"} today:{" "}
              {primers.map((p, idx) => (
                <React.Fragment key={p.id}>
                  {idx > 0 && ", "}
                  <button className="link-btn" onClick={() => actions.onOpenGuide(p.id)}>
                    {p.title} primer
                  </button>
                </React.Fragment>
              ))}
            </p>
          )}
        </div>
      )}
    </section>
  );
}

/** A week laid out day by day, so the plan is something to follow one sitting at a time. */
function WeekDays({ week, tags, refresh, actions }: { week: PrepWeek; tags: MistakeTag[]; refresh: () => void; actions: TaskActions }) {
  // A pattern's primer is offered on the first day that has one of its problems.
  const seen = new Set<string>();
  const primersByDay = week.days.map((d) => {
    const out: Array<{ id: string; title: string }> = [];
    for (const i of d.items) {
      if (i.type !== "problem" || !i.primerId || seen.has(i.patternId)) continue;
      seen.add(i.patternId);
      out.push({ id: i.primerId, title: i.patternTitle });
    }
    return out;
  });
  const today = week.days.find((d) => d.state === "today");
  const waiting = week.days
    .filter((d) => !d.catchUp && (d.state === "behind" || (today && d.day < today.day)))
    .reduce((s, d) => s + d.left, 0);
  const catchDay = week.days.find((d) => d.catchUp);
  const jump = (n: number) => document.getElementById(`plan-day-${n}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  return (
    <>
      <nav className="plan-daystrip" aria-label="Days of this week">
        {week.days.map((d) => (
          <button key={d.day} className="plan-daychip" data-state={d.state} data-catchup={d.catchUp} onClick={() => jump(d.day)}>
            <span className="plan-daychip-name">{d.label}</span>
            <span className="plan-daychip-dot" aria-hidden>
              {d.state === "done" ? <Check size={11} strokeWidth={3} /> : null}
            </span>
            <span className="plan-daychip-sub">
              {d.off ? "–" : d.catchUp ? "free" : d.total ? `${d.total - d.left}/${d.total}` : "rest"}
            </span>
          </button>
        ))}
      </nav>
      <p className="plan-flex-note">
        Miss a day and its work moves to the next one{catchDay ? `, with ${WEEKDAY_LONG[catchDay.label] ?? catchDay.label} kept free to catch up` : ""}.
        Finish early and you can start the next day whenever you like.
      </p>
      <div className="plan-days">
        {week.days.map((d, idx) => (
          <DayCard key={d.day} d={d} waiting={waiting} tags={tags} refresh={refresh} actions={actions} primers={primersByDay[idx]} />
        ))}
      </div>
      {week.extras.length > 0 && (
        <details className="card prep-section plan-extras">
          <summary>
            Extra problems for this week's patterns <span className="plan-extras-n">{week.extras.length}, optional</span>
          </summary>
          <ul className="prep-list">
            {week.extras.map((p) => (
              <ProblemRow key={p.id} p={p} tags={tags} onLogged={refresh} />
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

/** The plan: one week laid out day by day, with the plan's weeks as tiles beside readiness in the side rail. */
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

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!plan) return <div className="learn-home"><div className="learn-loading">Loading your plan…</div></div>;
  if (!plan.plan)
    return (
      <div className="learn-home prep">
        <PlanSetup defaults={plan.defaults} timelines={plan.timelines} onSaved={() => refresh()} />
      </div>
    );

  if (editing)
    return (
      <div className="learn-home prep">
        <PlanSetup
          defaults={plan.defaults}
          timelines={plan.timelines}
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
  const r = plan.readiness;
  const actions = { onOpenTopic, onOpenGuide, onOpenDesign, onNavigate };

  const shownSummary = plan.weeks.find((w) => w.week === shown);
  const shownDates = week && week.week === shown ? `${day(week.startDate)} to ${day(week.endDate)}` : "";
  const todayDay = week?.days.find((d) => d.state === "today");
  const range = `${day(plan.plan.startDate)} to ${day(plan.plan.endDate)}`;

  return (
    <div className="plan-panes">
      <main className="plan-detail" aria-labelledby="plan-week-title">
        <header className="plan-detail-head">
          <div className="plan-detail-kicker">
            Week {shown} of {lastWeek}
            {shownSummary?.short ? " (short)" : ""} · {shownSummary?.phase}
            {shownDates && ` · ${shownDates}`}
            {shown === cur && <span className="plan-now">This week</span>}
          </div>
          <div className="plan-detail-titlerow">
            <h1 id="plan-week-title" className="plan-detail-title">
              {week?.focus ?? shownSummary?.focus}
            </h1>
            <div className="prep-week-nav plan-week-nav">
              <button className="icon-btn" onClick={() => setWeekN(Math.max(1, shown - 1))} disabled={shown <= 1} aria-label="Previous week">
                <ChevronLeft size={16} />
              </button>
              <button className="icon-btn" onClick={() => setWeekN(Math.min(lastWeek, shown + 1))} disabled={shown >= lastWeek} aria-label="Next week">
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
          {week && week.week === shown && (
            <p className="plan-detail-sub">
              {week.days.reduce((s, d) => s + d.total - d.left, 0)} of {week.days.reduce((s, d) => s + d.total, 0)} done
              {todayDay ? ` · today is ${WEEKDAY_LONG[todayDay.label] ?? todayDay.label}: ${todayDay.title}` : ""}
            </p>
          )}
        </header>

        {week && week.week === shown ? (
          <WeekDays week={week} tags={tags} refresh={refresh} actions={actions} />
        ) : (
          <div className="learn-loading">Loading week {shown}…</div>
        )}
      </main>

      <aside className="plan-side" aria-label="Weeks, readiness and plan">
        <WeekTiles weeks={plan.weeks} cur={cur} shown={shown} onPick={setWeekN} range={range} />
        {r && (
          <section className="plan-side-block" aria-labelledby="plan-ready-title">
            <h2 id="plan-ready-title">Readiness</h2>
            <ul className="plan-ready">
              {(["dsa", "lld", "hld"] as const).map((k) => (
                <li key={k}>
                  <div className="plan-ready-line">
                    <span>{TRACK_LABEL[k]}</span>
                    <strong>{r[k].readiness}%</strong>
                  </div>
                  <div className="prep-ready-bar" aria-hidden>
                    <span style={{ width: `${Math.min(100, r[k].readiness)}%` }} />
                  </div>
                  <div className="plan-ready-sub">
                    {r[k].done} of {r[k].total} {k === "dsa" ? "problems" : "tasks"}
                  </div>
                </li>
              ))}
            </ul>
            <p className="prep-note">How much of the plan you have covered, times how well recent work went.</p>
            {paceLine(plan.pace) && <p className="prep-note">{paceLine(plan.pace)}</p>}
          </section>
        )}
        {cur === 0 && (
          <section className="plan-side-block" aria-label="Start early">
            <p className="plan-side-text">Starts {day(plan.plan.startDate)}. Want to begin now?</p>
            <div className="plan-side-actions">
              <button className="btn-primary" onClick={() => void startNow()}>
                Start today instead
              </button>
            </div>
          </section>
        )}
        <PlanSettingsPanel
          plan={plan.plan}
          onChanged={() => {
            setWeekN(null);
            refresh();
          }}
          onEdit={() => setEditing(true)}
          lastChange={plan.pace?.lastChange ?? null}
        />
      </aside>
    </div>
  );
};
