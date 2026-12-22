import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AnimatePresence } from "framer-motion";
import { ArrowRight, BookOpen, Dumbbell, Hammer, MessageSquareText, Mic, NotebookPen, RefreshCw, Timer, Wrench } from "lucide-react";
import type { Route } from "../router";
import { api } from "../api/client";
import { prepApi, type CheckOverview, type MachineOverview, type RepairOverview, type DrillStats, type MockSummary, type PrepDsa } from "../api/prep";
import { ProblemRow, day } from "./PrepParts";
import { SurveySheet } from "./SurveySheet";

interface PracticeViewProps {
  onNavigate: (r: Route) => void;
  onOpenGuide: (id: string) => void;
}

/** Everything that tests recall, in one place: what is due, quick drills, mocks and the mistakes to fix. */
export const PracticeView: React.FC<PracticeViewProps> = ({ onNavigate, onOpenGuide }) => {
  const [dsa, setDsa] = useState<PrepDsa | null>(null);
  const [reviewDue, setReviewDue] = useState<number | null>(null);
  const [drills, setDrills] = useState<DrillStats | null>(null);
  const [mocks, setMocks] = useState<MockSummary[]>([]);
  const [checks, setChecks] = useState<CheckOverview[]>([]);
  const [builds, setBuilds] = useState<MachineOverview[]>([]);
  const [repairs, setRepairs] = useState<RepairOverview[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setDsa(await prepApi.dsa());
    } catch (e) {
      setError((e as Error).message);
    }
    api.getReviewQueue(1).then((q) => setReviewDue(Math.min(q.due, Math.max(0, q.dailyCap - q.reviewedToday))), () => setReviewDue(0));
    prepApi.drillStats().then(setDrills, () => setDrills(null));
    prepApi.mocks().then((m) => setMocks(m.mocks), () => setMocks([]));
    prepApi.machines().then((m) => setBuilds(m.builds), () => setBuilds([]));
    prepApi.repairs().then((r) => setRepairs(r.projects), () => setRepairs([]));
    prepApi.checks().then((c) => setChecks(c.checks), () => setChecks([]));
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const due = useMemo(
    () =>
      (dsa?.patterns ?? [])
        .flatMap((p) => p.problems)
        .filter((p) => p.due && !p.retired)
        .sort((a, b) => (a.dueOn ?? "").localeCompare(b.dueOn ?? "")),
    [dsa],
  );
  const weakest = useMemo(
    () =>
      (drills?.patterns ?? [])
        .filter((p) => p.answered >= 3)
        .map((p) => ({ ...p, rate: p.right / p.answered }))
        .sort((a, b) => a.rate - b.rate)
        .slice(0, 3),
    [drills],
  );

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;

  return (
    <div className="learn-home practice">
      <header className="practice-head">
        <h1 className="today-title">Practice</h1>
        <p className="today-sub">Recall beats rereading. Clear what is due first, then drill your weakest patterns.</p>
      </header>

      <section className="card today-block" aria-labelledby="practice-due">
        <header className="today-block-head">
          <RefreshCw size={15} aria-hidden className="today-block-icon" />
          <h2 id="practice-due">Due now</h2>
          <span className="today-block-min">{due.length + (reviewDue ?? 0) === 0 ? "All clear" : `${due.length + (reviewDue ?? 0)} item${due.length + (reviewDue ?? 0) === 1 ? "" : "s"}`}</span>
        </header>
        {due.length === 0 && !reviewDue && (
          <>
            <p className="today-empty">Nothing due. Re-solves come back 1, 3, 7 and 14 days after an attempt.</p>
            <SurveySheet variant="rest" seed={`practice:${new Date().toDateString()}`} />
          </>
        )}
        {due.length > 0 && (
          <ul className="prep-list">
            <AnimatePresence initial={false}>
              {due.map((p) => (
                <ProblemRow key={p.id} p={p} tags={dsa?.mistakeTags ?? []} onLogged={() => void load()} note={`Re-solve · due ${day(p.dueOn)}`} />
              ))}
            </AnimatePresence>
          </ul>
        )}
        <div className="today-inline">
          <BookOpen size={14} aria-hidden />
          <span>{reviewDue ? `${reviewDue} review card${reviewDue === 1 ? "" : "s"} due from finished chapters` : "Review cards from finished chapters"}</span>
          <button className="btn-secondary prep-log-btn" onClick={() => onNavigate({ name: "review" })}>
            {reviewDue ? "Review" : "Open"}
          </button>
          <button className="link-btn" onClick={() => onNavigate({ name: "review", all: true })}>
            All cards and quizzes
          </button>
        </div>
      </section>

      <div className="practice-grid">
        <section className="card today-block" aria-labelledby="practice-drill">
          <header className="today-block-head">
            <Dumbbell size={15} aria-hidden className="today-block-icon" />
            <h2 id="practice-drill">Pattern drill</h2>
            <span className="today-block-min">5 min</span>
          </header>
          <p className="today-note">Read a problem, name the pattern. Misses come back first next time.</p>
          {weakest.length > 0 && (
            <ul className="practice-stats">
              {weakest.map((p) => (
                <li key={p.patternId}>
                  <span>{p.title}</span>
                  <span className="today-progress" aria-hidden>
                    <span style={{ width: `${Math.round(p.rate * 100)}%` }} />
                  </span>
                  <span className="today-meter-num">{Math.round(p.rate * 100)}%</span>
                </li>
              ))}
            </ul>
          )}
          <button className="btn-primary today-cta" onClick={() => onNavigate({ name: "patternDrill" })}>
            Start a drill <ArrowRight size={14} aria-hidden />
          </button>
        </section>

        <section className="card today-block" aria-labelledby="practice-mistakes">
          <header className="today-block-head">
            <NotebookPen size={15} aria-hidden className="today-block-icon" />
            <h2 id="practice-mistakes">Mistakes to fix</h2>
          </header>
          {dsa && dsa.mistakes.length > 0 ? (
            <ul className="prep-mistakes">
              {dsa.mistakes.slice(0, 4).map((m) => (
                <li key={m.id}>
                  <span>{m.label}</span>
                  <span className="prep-task-min">{m.count}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="today-note">Tag the main mistake when you log an attempt; patterns show up here.</p>
          )}
          <button className="btn-secondary" onClick={() => onNavigate({ name: "mistakes" })}>
            Open the journal
          </button>
        </section>
      </div>

      <section className="card today-block" aria-labelledby="practice-stories">
        <header className="today-block-head">
          <MessageSquareText size={15} aria-hidden className="today-block-icon" />
          <h2 id="practice-stories">Behavioural rounds</h2>
        </header>
        <p className="today-note">Most loops ask how you work as well as what you can build. Write six stories, and learn to explain one project.</p>
        <div className="check-links">
          <button className="btn-secondary" onClick={() => onNavigate({ name: "stories" })}>Open your story bank</button>
          <button className="link-btn" onClick={() => onOpenGuide("behavioral-stories")}>Lesson: strong stories</button>
          <button className="link-btn" onClick={() => onOpenGuide("project-walkthrough")}>Lesson: explain a system you built</button>
        </div>
      </section>

      <section className="card today-block" aria-labelledby="practice-machine">
        <header className="today-block-head">
          <Hammer size={15} aria-hidden className="today-block-icon" />
          <h2 id="practice-machine">Machine coding</h2>
        </header>
        <p className="today-note">An empty file, a brief and 90 minutes. Then questions about your own code.</p>
        <ul className="practice-mocks">
          {builds.map((b) => {
            const last = b.runs[0];
            return (
              <li key={b.id}>
                <div>
                  <div className="practice-mock-title">{b.title}</div>
                  <div className="prep-java-why">
                    {b.minutes} min{last ? ` · ${last.finished ? `${last.confidence} on ${day(last.startedOn)}` : `started ${day(last.startedOn)}, not finished`}` : ""}
                  </div>
                </div>
                <button className="btn-secondary prep-log-btn" onClick={() => onNavigate({ name: "machine", id: b.id })}>
                  {last ? "Open" : "Start"}
                </button>
              </li>
            );
          })}
        </ul>
      </section>

      <section className="card today-block" aria-labelledby="practice-repair">
        <header className="today-block-head">
          <Wrench size={15} aria-hidden className="today-block-icon" />
          <h2 id="practice-repair">Repair a project</h2>
        </header>
        <p className="today-note">Download a small Python project with failing tests, and fix it in your own editor with your own assistant.</p>
        <ul className="practice-mocks">
          {repairs.map((p) => {
            const last = p.runs[0];
            return (
              <li key={p.id}>
                <div>
                  <div className="practice-mock-title">{p.title}</div>
                  <div className="prep-java-why">
                    {p.minutes} min{last ? ` · ${last.finished ? `${last.confidence} on ${day(last.startedOn)}` : `started ${day(last.startedOn)}, not finished`}` : ""}
                  </div>
                </div>
                <button className="btn-secondary prep-log-btn" onClick={() => onNavigate({ name: "repair", id: p.id })}>
                  {last ? "Open" : "Start"}
                </button>
              </li>
            );
          })}
        </ul>
        <div className="check-links">
          <button className="link-btn" onClick={() => onOpenGuide("repair-unknown-code")}>Lesson: fix code you have never seen</button>
        </div>
      </section>

      <section className="card today-block" aria-labelledby="practice-assessments">
        <header className="today-block-head">
          <Timer size={15} aria-hidden className="today-block-icon" />
          <h2 id="practice-assessments">Online assessments</h2>
        </header>
        <p className="today-note">Two or three unseen problems in 90 minutes, then a look at where the time went.</p>
        <ul className="practice-mocks">
          {checks.filter((c) => c.assessment).map((c) => {
            const last = c.runs[0];
            return (
              <li key={c.id}>
                <div>
                  <div className="practice-mock-title">{c.title}</div>
                  <div className="prep-java-why">
                    {c.minutes} min{last ? ` · ${last.finished ? `${last.confidence} on ${day(last.startedOn)}` : `started ${day(last.startedOn)}, not finished`}` : ""}
                  </div>
                </div>
                <button className="btn-secondary prep-log-btn" onClick={() => onNavigate({ name: "check", id: c.id })}>
                  {c.runs.length ? "Open" : "Start"}
                </button>
              </li>
            );
          })}
        </ul>
      </section>

      <section className="card today-block" aria-labelledby="practice-checks">
        <header className="today-block-head">
          <Timer size={15} aria-hidden className="today-block-icon" />
          <h2 id="practice-checks">Timed checks</h2>
        </header>
        <ul className="practice-mocks">
          {checks.filter((c) => !c.assessment).map((c) => {
            const last = c.runs[0];
            return (
              <li key={c.id}>
                <div>
                  <div className="practice-mock-title">{c.title}</div>
                  <div className="prep-java-why">
                    {c.minutes} min{last ? ` · ${last.finished ? `${last.confidence} on ${day(last.startedOn)}` : `started ${day(last.startedOn)}, not finished`}` : ""}
                  </div>
                </div>
                <button className="btn-secondary prep-log-btn" onClick={() => onNavigate({ name: "check", id: c.id })}>
                  {c.runs.length ? "Open" : "Start"}
                </button>
              </li>
            );
          })}
        </ul>
      </section>

      <section className="card today-block" aria-labelledby="practice-mocks">
        <header className="today-block-head">
          <Mic size={15} aria-hidden className="today-block-icon" />
          <h2 id="practice-mocks">Mock interviews</h2>
        </header>
        <ul className="practice-mocks">
          {mocks.map((m) => {
            const last = m.runs[m.runs.length - 1];
            const score = last?.score?.peer ?? last?.score?.self ?? null;
            return (
              <li key={m.id}>
                <div>
                  <div className="practice-mock-title">{m.title}</div>
                  <div className="prep-java-why">
                    Week {m.week} · {m.minutes} min
                    {last ? ` · last run ${day(last.startedOn)}${score !== null ? `, scored ${score} of 4` : last.finished ? "" : ", not finished"}` : ""}
                  </div>
                </div>
                <button className="btn-secondary prep-log-btn" onClick={() => onNavigate({ name: "mock", id: m.id })}>
                  {m.runs.length ? "Open" : "Start"}
                </button>
              </li>
            );
          })}
        </ul>
      </section>

      {drills && drills.misses.length > 0 && (
        <section className="card today-block" aria-labelledby="practice-misses">
          <header className="today-block-head">
            <BookOpen size={15} aria-hidden className="today-block-icon" />
            <h2 id="practice-misses">Recent drill misses</h2>
          </header>
          <ul className="today-next">
            {drills.misses.slice(0, 4).map((m) => (
              <li key={`${m.itemId}-${m.answeredOn}`}>
                <span>{m.prompt}</span>{" "}
                {m.primerId ? (
                  <button className="link-btn" onClick={() => onOpenGuide(m.primerId!)}>
                    {m.pattern} primer
                  </button>
                ) : (
                  <span className="prep-java-why">{m.pattern}</span>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};
