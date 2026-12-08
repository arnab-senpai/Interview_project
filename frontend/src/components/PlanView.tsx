import type { Route } from "../router";
import React, { useCallback, useEffect, useState } from "react";
import { CalendarDays, Check, ChevronLeft, ChevronRight, Clock, ExternalLink, RefreshCw, Target } from "lucide-react";
import {
  prepApi,
  type MistakeTag,
  type PrepCard,
  type PrepConfidence,
  type PrepDsa,
  type PrepPlan,
  type PrepPlanResponse,
  type PrepProblem,
  type PrepResult,
  type PrepTask,
  type PrepToday,
  type PrepWeek,
} from "../api/prep";

interface PlanViewProps {
  /** Open a chapter or design of this app that a task points at. */
  onOpenTopic: (topicId: string) => void;
  /** Open a primer, LLD chapter or LLD problem page. */
  onOpenGuide: (guideId: string) => void;
  onOpenDesign: (designId: string) => void;
  onNavigate: (r: Route) => void;
}

const RESULT_LABEL: Record<PrepResult, string> = {
  clean: "Solved clean",
  hint: "With a hint",
  solution: "Read the solution",
  failed: "Couldn't solve",
};
const TRACK_LABEL = { dsa: "DSA", lld: "LLD", hld: "HLD", practice: "Practice" } as const;
const KIND_LABEL: Record<PrepTask["kind"], string> = {
  study: "Study",
  problem: "Problem",
  design: "Design",
  mock: "Mock",
  check: "Check",
  drill: "Drill",
};
const PRACTICE = new Set<PrepTask["kind"]>(["problem", "design", "mock", "check", "drill"]);

function day(iso: string | null | undefined): string {
  if (!iso) return "";
  return new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
}

/** The coming Monday (today if it is Monday), as a local YYYY-MM-DD. */
function nextMonday(): string {
  const d = new Date();
  d.setDate(d.getDate() + ((8 - d.getDay()) % 7));
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function SetupCard({ defaults, onSaved }: { defaults: PrepPlanResponse["defaults"]; onSaved: () => void }) {
  const [start, setStart] = useState(nextMonday());
  const [hours, setHours] = useState(defaults.hoursPerWeek);
  const [level, setLevel] = useState<PrepPlan["level"]>("sde2-senior");
  const [language, setLanguage] = useState<PrepPlan["language"]>("python");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      await prepApi.savePlan({ startDate: start, hoursPerWeek: hours, level, language });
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
      <h1 id="prep-setup-title" className="learn-next-title">Set up your path to interview ready</h1>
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
      <p className="prep-note">LLD concurrency tasks use Java whatever you pick here; each says why.</p>
      {error && <p className="prep-error">{error}</p>}
      <div className="learn-next-actions">
        <button className="btn-primary learn-next-btn" onClick={save} disabled={busy}>
          Start the plan
        </button>
      </div>
    </section>
  );
}

function AttemptForm({ problem, tags, onDone }: { problem: PrepProblem; tags: MistakeTag[]; onDone: (msg: string) => void }) {
  const [minutes, setMinutes] = useState(25);
  const [result, setResult] = useState<PrepResult | null>(null);
  const [mistake, setMistake] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const save = async () => {
    if (!result) return;
    setBusy(true);
    try {
      const r = await prepApi.logAttempt(problem.id, { minutes, result, mistake: mistake || null, note: note || null });
      onDone(r.retired ? `${problem.title}: retired, two clean re-solves in a row` : `${problem.title}: back on ${day(r.nextDueOn)}`);
    } catch (e) {
      onDone((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="prep-attempt" role="group" aria-label={`Log ${problem.title}`}>
      <div className="prep-results">
        {(Object.keys(RESULT_LABEL) as PrepResult[]).map((r) => (
          <button key={r} type="button" className="prep-chip" data-on={result === r} data-result={r} onClick={() => setResult(r)}>
            {RESULT_LABEL[r]}
          </button>
        ))}
      </div>
      <div className="prep-form prep-form-tight">
        <label>
          <span>Minutes</span>
          <input type="number" min={1} max={300} value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} />
        </label>
        <label>
          <span>Main mistake</span>
          <select value={mistake} onChange={(e) => setMistake(e.target.value)}>
            <option value="">None</option>
            {tags.map((t) => (
              <option key={t.id} value={t.id}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        <label className="prep-wide">
          <span>One line to remember</span>
          <input type="text" maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. sort first, then two pointers" />
        </label>
      </div>
      <button className="btn-primary" onClick={save} disabled={!result || busy}>
        Save attempt
      </button>
    </div>
  );
}

function ProblemRow({ p, tags, onLogged }: { p: PrepProblem; tags: MistakeTag[]; onLogged: (msg: string) => void }) {
  const [open, setOpen] = useState(false);
  const status = p.retired
    ? "Retired"
    : p.due
      ? "Re-solve due"
      : p.lastResult
        ? `${RESULT_LABEL[p.lastResult]}${p.dueOn ? ` · back ${day(p.dueOn)}` : ""}`
        : "";
  return (
    <li className="prep-problem">
      <div className="prep-problem-line">
        <span className="prep-diff" data-d={p.difficulty}>
          {p.difficulty}
        </span>
        <a href={p.url} target="_blank" rel="noreferrer" className="prep-problem-title">
          {p.title} <ExternalLink size={12} aria-hidden />
        </a>
        <span className="prep-problem-meta">{p.patternTitle}</span>
        {status && <span className="prep-problem-status" data-due={Boolean(p.due)}>{status}</span>}
        <button className="btn-secondary prep-log-btn" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
          {open ? "Close" : "Log"}
        </button>
      </div>
      {open && (
        <AttemptForm
          problem={p}
          tags={tags}
          onDone={(msg) => {
            setOpen(false);
            onLogged(msg);
          }}
        />
      )}
    </li>
  );
}

function TaskRow({ t, onChanged, onOpenTopic, onOpenGuide, onOpenDesign, onNavigate }: {
  t: PrepTask;
  onChanged: () => void;
  onOpenTopic: (id: string) => void;
  onOpenGuide: (id: string) => void;
  onOpenDesign: (id: string) => void;
  onNavigate: (r: Route) => void;
}) {
  const [asking, setAsking] = useState(false);
  const set = async (done: boolean, confidence: PrepConfidence | null = null) => {
    setAsking(false);
    await prepApi.setTask(t.id, { done, confidence });
    onChanged();
  };
  const toggle = () => {
    if (t.done) void set(false);
    else if (PRACTICE.has(t.kind)) setAsking(true);
    else void set(true);
  };
  return (
    <li className="prep-task" data-done={Boolean(t.done)}>
      <div className="prep-task-line">
        <button className="prep-check" onClick={toggle} aria-pressed={Boolean(t.done)} aria-label={t.done ? `Mark ${t.title} not done` : `Mark ${t.title} done`}>
          {t.done && <Check size={13} aria-hidden />}
        </button>
        <span className="prep-task-track" data-track={t.track}>
          {TRACK_LABEL[t.track]} · {KIND_LABEL[t.kind]}
        </span>
        <span className="prep-task-title">{t.title}</span>
        {t.language === "java" && (
          <span className="prep-lang" title={t.javaReason ?? undefined}>
            Java
          </span>
        )}
        <span className="prep-task-min">{t.minutes} min</span>
        {t.drillUpToWeek ? (
          <button className="btn-primary prep-log-btn" onClick={() => onNavigate({ name: "patternDrill", taskId: t.id })}>
            {t.done ? "Again" : "Start"}
          </button>
        ) : t.mockId ? (
          <button className="btn-primary prep-log-btn" onClick={() => onNavigate({ name: "mock", id: t.mockId! })}>
            {t.done ? "Open" : "Start"}
          </button>
        ) : t.designId ? (
          <button className="btn-primary prep-log-btn" onClick={() => onOpenDesign(t.designId!)}>
            {t.done ? "Again" : "Start"}
          </button>
        ) : (t.guideId || t.topicId) && (
          <button className="btn-secondary prep-log-btn" onClick={() => (t.guideId ? onOpenGuide(t.guideId) : onOpenTopic(t.topicId!))}>
            {t.guideId ? "Read" : "Open"}
          </button>
        )}
      </div>
      {t.language === "java" && t.javaReason && <p className="prep-java-why">Why Java: {t.javaReason}</p>}
      {t.done && t.confidence && <p className="prep-java-why">Felt {t.confidence}</p>}
      {asking && (
        <div className="prep-results" role="group" aria-label="How did it go?">
          <span className="prep-ask">How did it go?</span>
          {(["shaky", "ok", "solid"] as PrepConfidence[]).map((c) => (
            <button key={c} className="prep-chip" onClick={() => void set(true, c)}>
              {c === "ok" ? "OK" : c[0].toUpperCase() + c.slice(1)}
            </button>
          ))}
        </div>
      )}
    </li>
  );
}

function TodayCard({ c, tags, onLogged, onChanged, onOpenTopic, onOpenGuide, onOpenDesign, onNavigate }: {
  c: PrepCard;
  tags: MistakeTag[];
  onLogged: (msg: string) => void;
  onChanged: () => void;
  onOpenTopic: (id: string) => void;
  onOpenGuide: (id: string) => void;
  onOpenDesign: (id: string) => void;
  onNavigate: (r: Route) => void;
}) {
  const primers = Array.from(new Set((c.problems ?? []).map((p) => p.primerId).filter((x): x is string => Boolean(x))));
  return (
    <section className="card prep-card" data-kind={c.kind}>
      <header className="prep-card-head">
        <span className="prep-card-icon" aria-hidden>
          {c.kind === "resolve" ? <RefreshCw size={15} /> : c.kind === "dsa" ? <Target size={15} /> : <CalendarDays size={15} />}
        </span>
        <div>
          <h3>{c.title}</h3>
          <p>{c.reason}</p>
        </div>
        <span className="learn-next-time">
          <Clock size={13} aria-hidden /> {c.minutes} min
        </span>
      </header>
      {primers.length > 0 && c.kind === "dsa" && (
        <div className="prep-primer-links">
          {primers.map((id) => (
            <button key={id} className="link-btn" onClick={() => onOpenGuide(id)}>
              Read the primer first: {c.problems?.find((p) => p.primerId === id)?.patternTitle}
            </button>
          ))}
        </div>
      )}
      {c.problems && (
        <ul className="prep-list">
          {c.problems.map((p) => (
            <ProblemRow key={p.id} p={p} tags={tags} onLogged={onLogged} />
          ))}
        </ul>
      )}
      {c.tasks && (
        <ul className="prep-list">
          {c.tasks.map((t) => (
            <TaskRow key={t.id} t={t} onChanged={onChanged} onOpenTopic={onOpenTopic} onOpenGuide={onOpenGuide} onOpenDesign={onOpenDesign} onNavigate={onNavigate} />
          ))}
        </ul>
      )}
    </section>
  );
}

export const PlanView: React.FC<PlanViewProps> = ({ onOpenTopic, onOpenGuide, onOpenDesign, onNavigate }) => {
  const [plan, setPlan] = useState<PrepPlanResponse | null>(null);
  const [today, setToday] = useState<PrepToday | null>(null);
  const [week, setWeek] = useState<PrepWeek | null>(null);
  const [weekN, setWeekN] = useState<number | null>(null);
  const [dsa, setDsa] = useState<PrepDsa | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const p = await prepApi.plan();
      setPlan(p);
      if (!p.plan) return;
      const [t, d] = await Promise.all([prepApi.today(), prepApi.dsa()]);
      setToday(t);
      setDsa(d);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!plan?.plan) return;
    const n = weekN ?? Math.min(12, Math.max(1, plan.currentWeek ?? 1));
    prepApi.week(n).then(setWeek, (e) => setError((e as Error).message));
  }, [plan, weekN]);

  const refresh = (msg?: string) => {
    if (msg) setToast(msg);
    void load();
  };

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!plan) return <div className="learn-home"><div className="learn-loading">Loading your plan…</div></div>;
  if (!plan.plan) return <div className="learn-home prep"><SetupCard defaults={plan.defaults} onSaved={() => refresh()} /></div>;

  const tags = dsa?.mistakeTags ?? [];
  const r = plan.readiness;
  const cur = plan.currentWeek ?? 0;
  const shown = week?.week ?? Math.min(12, Math.max(1, cur));
  const summary = plan.weeks.find((w) => w.week === Math.min(12, Math.max(1, cur)));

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
                  <span style={{ width: `${Math.min(100, r[k].coverage * 100)}%` }} />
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
      </section>

      {toast && (
        <div className="prep-toast" role="status">
          {toast}
          <button className="prep-toast-x" onClick={() => setToast(null)} aria-label="Dismiss">
            ×
          </button>
        </div>
      )}

      <h2 className="prep-h2">
        Today{today ? ` · ${today.minutes} min` : ""}
        {today?.isBuffer ? " · catch-up day" : ""}
      </h2>
      {today?.state === "not_started" && <p className="prep-empty">Your plan starts on {day(today.startsOn)}. Week 1 is below so you can look ahead.</p>}
      {today?.state === "finished" && <p className="prep-empty">All twelve weeks are done. Keep re-solving what comes due.</p>}
      {today?.state === "active" && today.cards.length === 0 && <p className="prep-empty">Nothing left for today. The rest of the week is below.</p>}
      <div className="prep-cards">
        {today?.cards.map((c, i) => (
          <TodayCard key={`${c.kind}-${i}`} c={c} tags={tags} onLogged={refresh} onChanged={() => refresh()} onOpenTopic={onOpenTopic} onOpenGuide={onOpenGuide} onOpenDesign={onOpenDesign} onNavigate={onNavigate} />
        ))}
      </div>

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
                <TaskRow key={t.id} t={t} onChanged={() => refresh()} onOpenTopic={onOpenTopic} onOpenGuide={onOpenGuide} onOpenDesign={onOpenDesign} onNavigate={onNavigate} />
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

      <section className="card prep-section prep-tools">
        <div>
          <h3>Practice tools</h3>
          <p className="prep-java-why">A quick pattern drill any day, and the journal of what went wrong before a mock.</p>
        </div>
        <div className="prep-tools-btns">
          <button className="btn-secondary" onClick={() => onNavigate({ name: "patternDrill" })}>Recognition drill</button>
          <button className="btn-secondary" onClick={() => onNavigate({ name: "mistakes" })}>Mistake journal</button>
        </div>
      </section>

      {dsa && dsa.mistakes.length > 0 && (
        <section className="card prep-section">
          <h3>Your most common mistakes</h3>
          <ul className="prep-mistakes">
            {dsa.mistakes.map((m) => (
              <li key={m.id}>
                <span>{m.label}</span>
                <span className="prep-task-min">{m.count}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};
