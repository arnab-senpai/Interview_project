import type { Route } from "../router";
import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { prepApi, type PrepDsa, type PrepPlan, type PrepPlanResponse, type PrepWeek } from "../api/prep";
import { ProblemRow, TRACK_LABEL, TaskRow, day, thisMonday } from "./PrepParts";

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

/** The coming Monday (today if it is Monday), as a local YYYY-MM-DD. */
function nextMonday(): string {
  const d = new Date();
  d.setDate(d.getDate() + ((8 - d.getDay()) % 7));
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/** Set up the plan, or change it later (current is the saved plan). Progress is kept when the plan changes. */
function SetupCard({ defaults, current, onSaved, onCancel }: { defaults: PrepPlanResponse["defaults"]; current?: PrepPlan; onSaved: () => void; onCancel?: () => void }) {
  const [start, setStart] = useState(current?.startDate ?? nextMonday());
  const [hours, setHours] = useState(current?.hoursPerWeek ?? defaults.hoursPerWeek);
  const [level, setLevel] = useState<PrepPlan["level"]>(current?.level ?? "sde2-senior");
  const [language, setLanguage] = useState<PrepPlan["language"]>(current?.language ?? "python");
  const [interview, setInterview] = useState(current?.interviewDate ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      await prepApi.savePlan({ startDate: start, hoursPerWeek: hours, level, language, interviewDate: interview || null });
      onSaved();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card prep-setup" aria-labelledby="prep-setup-title">
      <div className="learn-kicker">12-week plan</div>
      <h1 id="prep-setup-title" className="learn-next-title">{current ? "Change your plan" : "Set up your path to interview ready"}</h1>
      <p className="learn-next-reason">
        Twelve weeks of DSA patterns, LLD from basics and HLD layer by layer, with re-solves and four mocks. Weeks run Monday to
        Sunday; Friday is a catch-up evening.
      </p>
      <div className="prep-form">
        <label>
          <span>Start on</span>
          <input type="date" value={start} onChange={(e) => setStart(e.target.value)} />
        </label>
        <label>
          <span>Hours a week</span>
          <input type="number" min={3} max={60} value={hours} onChange={(e) => setHours(Number(e.target.value))} />
        </label>
        <label>
          <span>Interview date (optional)</span>
          <input type="date" value={interview} min={start} onChange={(e) => setInterview(e.target.value)} />
        </label>
        <label>
          <span>Target level</span>
          <select value={level} onChange={(e) => setLevel(e.target.value as PrepPlan["level"])}>
            <option value="sde1">SDE-1</option>
            <option value="sde2-senior">SDE-2 / Senior</option>
            <option value="staff">Staff</option>
          </select>
        </label>
        <label>
          <span>Main language</span>
          <select value={language} onChange={(e) => setLanguage(e.target.value as PrepPlan["language"])}>
            <option value="python">Python</option>
            <option value="java">Java</option>
          </select>
        </label>
      </div>
      <p className="prep-note">
        The plan fits your hours: with fewer hours it takes longer than 12 weeks. With an interview date it ends before that day,
        dropping stretch problems if it has to, and tells you what it dropped. LLD concurrency tasks use Java whatever you pick here.
      </p>
      {error && <p className="prep-error">{error}</p>}
      <div className="learn-next-actions">
        <button className="btn-primary learn-next-btn" onClick={save} disabled={busy}>
          {current ? "Save changes" : "Start the plan"}
        </button>
        {onCancel && (
          <button className="btn-secondary" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        )}
      </div>
    </section>
  );
}

/** The 12-week map: readiness by track, every week at a glance, and one week's tasks and problems. */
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
  const shown = weekN ?? Math.min(12, Math.max(1, cur));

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
  if (!plan.plan) return <div className="learn-home prep"><SetupCard defaults={plan.defaults} onSaved={() => refresh()} /></div>;

  if (editing)
    return (
      <div className="learn-home prep">
        <SetupCard
          defaults={plan.defaults}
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
      await prepApi.savePlan({ startDate: thisMonday() });
      setWeekN(null);
      refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const tags = dsa?.mistakeTags ?? [];
  const r = plan.readiness;
  const summary = plan.weeks.find((w) => w.week === Math.min(12, Math.max(1, cur)));
  const actions = { onOpenTopic, onOpenGuide, onOpenDesign, onNavigate };

  return (
    <div className="learn-home prep">
      <section className="card prep-hero">
        <div className="learn-kicker">
          {cur === 0 ? `Starts ${day(plan.plan.startDate)}` : cur > 12 ? "Plan finished" : `Week ${cur} of 12 · ${summary?.phase}`}
          <span className="prep-dates">
            {day(plan.plan.startDate)} to {day(plan.plan.endDate)} · {plan.plan.hoursPerWeek} h a week · {plan.plan.language === "python" ? "Python" : "Java"}
          </span>
        </div>
        <h1 className="learn-next-title">{summary?.focus ?? plan.title}</h1>
        {r && (
          <div className="prep-ready" role="list" aria-label="Readiness by track">
            {(["dsa", "lld", "hld"] as const).map((k) => (
              <div key={k} className="prep-ready-tile" role="listitem">
                <div className="prep-ready-head">{TRACK_LABEL[k]}</div>
                <div className="prep-ready-num">{r[k].readiness}%</div>
                <div className="prep-ready-bar" aria-hidden>
                  <span style={{ width: `${Math.min(100, r[k].readiness)}%` }} />
                </div>
                <div className="prep-ready-sub">
                  {r[k].done} of {r[k].total} {k === "dsa" ? "problems" : "tasks"}
                  {r[k].behind > 0 ? ` · ${r[k].behind} behind` : ""}
                </div>
              </div>
            ))}
          </div>
        )}
        <p className="prep-note">Readiness is how much of the plan you have covered, times how well recent work went.</p>
        <div className="learn-next-actions">
          {cur === 0 && (
            <button className="btn-primary" onClick={() => void startNow()}>
              Start this week instead
            </button>
          )}
          <button className="btn-secondary" onClick={() => setEditing(true)}>
            Edit plan
          </button>
        </div>
      </section>

      <section aria-labelledby="plan-map-title">
        <h2 id="plan-map-title" className="prep-h2">
          Twelve weeks
        </h2>
        <ol className="plan-map">
          {plan.weeks.map((w) => (
            <li key={w.week}>
              <button
                className="plan-map-week"
                data-current={w.week === cur}
                data-past={w.week < cur}
                aria-current={w.week === shown ? "true" : undefined}
                onClick={() => setWeekN(w.week)}
              >
                <span className="plan-map-n">
                  Week {w.week}
                  {w.week === cur ? " · now" : ""}
                </span>
                <span className="plan-map-phase">{w.phase}</span>
                <span className="plan-map-focus">{w.focus}</span>
              </button>
            </li>
          ))}
        </ol>
      </section>

      {week && (
        <>
          <div className="prep-week-head">
            <h2 className="prep-h2">
              Week {week.week} · {week.phase}
            </h2>
            <span className="prep-dates">
              {day(week.startDate)} to {day(week.endDate)}
            </span>
            <div className="prep-week-nav">
              <button className="icon-btn" onClick={() => setWeekN(Math.max(1, shown - 1))} disabled={shown <= 1} aria-label="Previous week">
                <ChevronLeft size={16} />
              </button>
              <button className="icon-btn" onClick={() => setWeekN(Math.min(12, shown + 1))} disabled={shown >= 12} aria-label="Next week">
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
          <p className="prep-focus">{week.focus}</p>
          <section className="card prep-section">
            <h3>Study and practice</h3>
            <ul className="prep-list">
              {week.tasks.map((t) => (
                <TaskRow key={t.id} t={t} onChanged={refresh} actions={actions} />
              ))}
            </ul>
          </section>
          <section className="card prep-section">
            <h3>
              DSA · {week.dsa.done} of {week.dsa.target} new problems
            </h3>
            {week.dsa.patterns.map((p) => (
              <div key={p.id} className="prep-pattern">
                <div className="prep-pattern-title">
                  {p.title}
                  {p.primerId && (
                    <button className="link-btn prep-primer-btn" onClick={() => onOpenGuide(p.primerId!)}>
                      Read the primer
                    </button>
                  )}
                </div>
                <p className="prep-pattern-signal">{p.signal}</p>
                <ul className="prep-list">
                  {p.problems.map((pr) => (
                    <ProblemRow key={pr.id} p={pr} tags={tags} onLogged={refresh} />
                  ))}
                </ul>
              </div>
            ))}
            {week.mixed && (
              <>
                <p className="prep-pattern-signal">Mixed week: unseen problems from every pattern. Time each one; 25 minutes for a medium.</p>
                <ul className="prep-list">
                  {week.dsa.pool.slice(0, 16).map((pr) => (
                    <ProblemRow key={pr.id} p={pr} tags={tags} onLogged={refresh} />
                  ))}
                </ul>
              </>
            )}
          </section>
        </>
      )}
    </div>
  );
};
