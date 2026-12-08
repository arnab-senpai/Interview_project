import type { Route } from "../router";
import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { prepApi, type PrepDsa, type PrepPlan, type PrepPlanResponse, type PrepWeek } from "../api/prep";
import { PlanSettingsPanel } from "./PlanSettingsPanel";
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
  const actions = { onOpenTopic, onOpenGuide, onOpenDesign, onNavigate };

  const shownSummary = plan.weeks.find((w) => w.week === shown);
  const shownDates = week && week.week === shown ? `${day(week.startDate)} to ${day(week.endDate)}` : "";

  return (
    <div className="plan-panes">
      <nav className="plan-rail" aria-label="Twelve weeks">
        <div className="plan-rail-head">
          12 weeks · {day(plan.plan.startDate)} to {day(plan.plan.endDate)}
        </div>
        <ol className="plan-rail-list">
          {plan.weeks.map((w) => (
            <li key={w.week}>
              <button
                className="plan-rail-week"
                data-current={w.week === cur}
                data-past={w.week < cur}
                aria-current={w.week === shown ? "true" : undefined}
                onClick={() => setWeekN(w.week)}
              >
                <span className="plan-rail-n">{w.week}</span>
                <span className="plan-rail-text">
                  <span className="plan-rail-focus">{w.focus}</span>
                  <span className="plan-rail-meta">
                    {w.phase}
                    {w.week === cur ? " · this week" : ""}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ol>
      </nav>

      <main className="plan-detail" aria-labelledby="plan-week-title">
        <header className="plan-detail-head">
          <div className="plan-detail-kicker">
            Week {shown} of 12 · {shownSummary?.phase}
            {shownDates && ` · ${shownDates}`}
            {shown === cur && <span className="plan-now">This week</span>}
          </div>
          <div className="plan-detail-titlerow">
            <h1 id="plan-week-title" className="plan-detail-title">
              {week?.focus ?? shownSummary?.focus}
            </h1>
            <div className="prep-week-nav plan-narrow-nav">
              <button className="icon-btn" onClick={() => setWeekN(Math.max(1, shown - 1))} disabled={shown <= 1} aria-label="Previous week">
                <ChevronLeft size={16} />
              </button>
              <button className="icon-btn" onClick={() => setWeekN(Math.min(12, shown + 1))} disabled={shown >= 12} aria-label="Next week">
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
          {week && (
            <p className="plan-detail-sub">
              {week.tasks.filter((t) => t.done).length} of {week.tasks.length} tasks done · {week.dsa.done} of {week.dsa.target} new problems
            </p>
          )}
        </header>

        {week && week.week === shown ? (
          <div className="plan-detail-grid">
            <section className="card prep-section" aria-labelledby="plan-study-title">
              <h2 id="plan-study-title">Study and practice</h2>
              <ul className="prep-list">
                {week.tasks.map((t) => (
                  <TaskRow key={t.id} t={t} onChanged={refresh} actions={actions} />
                ))}
              </ul>
            </section>
            <section className="card prep-section" aria-labelledby="plan-dsa-title">
              <h2 id="plan-dsa-title">
                DSA problems · {week.dsa.done} of {week.dsa.target}
              </h2>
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
          </div>
        ) : (
          <div className="learn-loading">Loading week {shown}…</div>
        )}
      </main>

      <aside className="plan-side" aria-label="Readiness and plan">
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
                    {r[k].behind > 0 ? ` · ${r[k].behind} behind` : ""}
                  </div>
                </li>
              ))}
            </ul>
            <p className="prep-note">How much of the plan you have covered, times how well recent work went.</p>
          </section>
        )}
        {cur === 0 && (
          <section className="plan-side-block" aria-label="Start early">
            <p className="plan-side-text">Starts {day(plan.plan.startDate)}. Want to begin now?</p>
            <div className="plan-side-actions">
              <button className="btn-primary" onClick={() => void startNow()}>
                Start this week instead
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
          behind={Boolean(r && (r.dsa.behind > 0 || r.lld.behind > 0 || r.hld.behind > 0))}
        />
      </aside>
    </div>
  );
};
