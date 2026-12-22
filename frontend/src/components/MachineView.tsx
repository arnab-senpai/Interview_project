import React, { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, CircleCheck, CircleX, Clock, LoaderCircle, Lock, Megaphone, Play, Timer } from "lucide-react";
import { prepApi, type MachineOverview, type MachineRun, type MachineStage } from "../api/prep";
import { renderMarkdown } from "../utils/markdown";
import { SaveNote, useAutosave } from "./AnswerPad";
import CodeBlock from "./CodeBlock";
import { Output, TestRow } from "./exercise/ExerciseJudge";
import { judge, pythonLoaded, type JudgeOutcome, type JudgeTest } from "./exercise/judgeClient";
import { clock } from "./MockParts";
import { day } from "./PrepParts";

const CodeEditor = lazy(() => import("./exercise/CodeEditor"));

type StageId = "must" | "hidden" | "surprise";
const STAGE: Record<StageId, string> = { must: "Must-have features", hidden: "Hidden scenarios", surprise: "The new request" };
const md = (text: string) => renderMarkdown(text, { code: (code, lang, key) => <CodeBlock key={key} code={code} lang={lang} /> });
const full = (r?: { passed: number; total: number }) => !!r && r.passed === r.total;

/** Machine coding: an empty file, a brief, one clock, tests in stages, then a review of your own code. */
export const MachineView: React.FC<{ buildId: string; onBack: () => void }> = ({ buildId, onBack }) => {
  const [build, setBuild] = useState<MachineOverview | null>(null);
  const [run, setRun] = useState<MachineRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const b = await prepApi.machine(buildId);
      const open = b.runs.find((r) => !r.finished) ?? b.runs[0];
      setRun(open ? await prepApi.machineRun(open.id) : null);
      setBuild(b);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [buildId]);
  useEffect(() => {
    void load();
  }, [load]);

  if (!build) return <div className="learn-home">{error ? <p className="prep-error">{error}</p> : <div className="learn-loading">Loading…</div>}</div>;

  const start = async () => {
    setError(null);
    try {
      setRun(await prepApi.startMachine(buildId));
    } catch (e) {
      setError((e as Error).message);
    }
  };

  if (run && !run.finished) return <Workspace key={run.id} run={run} onBack={onBack} onRun={setRun} />;
  if (run) return <Review key={run.id} run={run} runs={build.runs} onBack={onBack} onAgain={() => void start()} onOpen={(id) => void prepApi.machineRun(id).then(setRun)} />;

  return (
    <div className="learn-home guide">
      <article className="guide-article mock">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <div className="learn-kicker">
          Machine coding
          <span className="prep-dates">
            <Clock size={12} aria-hidden /> {build.minutes} min, then a review
          </span>
        </div>
        <h1 className="guide-title">{build.title}</h1>
        <p className="guide-summary">{build.summary}</p>
        <section className="writeup-rules">
          <h2>How this works</h2>
          <ol>
            <li>You get a brief and an empty file. The {build.minutes}-minute clock starts when you press the button, and it does not stop if you leave.</li>
            <li>Run the tests as often as you like. You can read the must-have tests from the start.</li>
            <li>When every must-have passes, hidden scenarios run too, and a new request comes in.</li>
            <li>At the end you answer questions about your own code, as in the next round, and compare it with a sample answer.</li>
          </ol>
          <p className="today-note">Python runs in this browser. Use a laptop: this is a lot of typing for a phone.</p>
          <button className="btn-primary" onClick={() => void start()}>
            <Timer size={15} aria-hidden /> Start the {build.minutes}-minute clock
          </button>
          {error && <p className="prep-error">{error}</p>}
        </section>
      </article>
    </div>
  );
};

/** Two panes over the whole window, so the build has the screen to itself. */
function Shell({ bar, left, right }: { bar: React.ReactNode; left: React.ReactNode; right: React.ReactNode }) {
  return (
    <div className="mc">
      <header className="mc-bar">{bar}</header>
      <div className="mc-panes">
        <div className="mc-left">{left}</div>
        <div className="mc-right">{right}</div>
      </div>
    </div>
  );
}

function Tabs<T extends string>({ tabs, open, onOpen, label }: { tabs: Array<{ id: T; name: React.ReactNode }>; open: T; onOpen: (t: T) => void; label: string }) {
  return (
    <div className="check-tabs mc-tabs" role="tablist" aria-label={label}>
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={t.id === open} className="prep-chip" data-on={t.id === open} onClick={() => onOpen(t.id)}>
          {t.name}
        </button>
      ))}
    </div>
  );
}

type Report = { stages: Partial<Record<StageId, JudgeTest[]>>; stopped: string | null; line: number | null; stdout: string; advice: string[] };

function seenKey(id: string) {
  return `systemcraft-machine-request:${id}`;
}
function readSeen(id: string): boolean {
  try {
    return window.localStorage.getItem(seenKey(id)) === "1";
  } catch {
    return false;
  }
}

function Workspace({ run, onBack, onRun }: { run: MachineRun; onBack: () => void; onRun: (r: MachineRun) => void }) {
  const [code, setCode] = useState(run.code);
  const [tab, setTab] = useState<"brief" | "tests" | "request">("brief");
  const [taken, setTaken] = useState(() => !!run.results.surprise || readSeen(run.id));
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<Report | null>(null);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [now, setNow] = useState(Date.now());
  const latest = useRef(run.code);
  const results = useRef<HTMLDivElement>(null);
  const { state, push, flush } = useAutosave((c: string) => prepApi.saveMachine(run.id, { code: c }));

  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);
  const used = () => Math.min(86400, Math.max(0, Math.round((Date.now() - new Date(run.startedAt).getTime()) / 1000)));
  const left = run.minutes * 60 - Math.max(0, Math.floor((now - new Date(run.startedAt).getTime()) / 1000));

  const change = (c: string) => {
    latest.current = c;
    setCode(c);
    push(c);
  };

  const test = async () => {
    if (busy) return;
    setBusy(true);
    setError(null);
    setAsking(false);
    if (!pythonLoaded()) setLoading(true);
    const src = latest.current;
    const next: Report = { stages: {}, stopped: null, line: null, stdout: "", advice: [] };
    const passed: Partial<Record<StageId, number>> = {};
    const take = (o: JudgeOutcome, stages: StageId[]) => {
      const tests = o.kind === "result" ? o.result.tests : o.kind === "timeout" ? o.finished : [];
      for (const s of stages) {
        const group = s === "must" ? "examples" : s === "hidden" ? "tests" : "change tests";
        const mine = tests.filter((t) => t.group === group);
        if (mine.length) {
          next.stages[s] = mine;
          passed[s] = mine.filter((t) => t.passed).length;
        }
      }
      if (o.kind === "timeout") {
        const overlap = o.running && /two buyers|two people/i.test(o.running.description) ? ` ${run.overlapNote ?? ""}` : "";
        next.stopped = `Stopped after ${o.seconds} seconds${o.running ? `, while testing: ${o.running.description}` : ""}.${overlap || " Check that every loop ends."}`;
      } else if (o.kind === "failed") next.stopped = `Python could not run here: ${o.message}. Reload the page and try again.`;
      else {
        next.stdout = next.stdout || o.result.stdout;
        const err = o.result.error;
        if (err) {
          next.stopped = `${err.kind === "syntax" ? "Python cannot read your file. " : err.kind === "runtime" ? "Your file stopped while loading. " : "These tests are broken, not your code. "}${err.message}${err.line ? ` (line ${err.line})` : ""}`;
          next.line = err.line;
        } else next.advice.push(...o.result.findings.map((f) => f.message));
        next.line ??= o.result.tests.find((t) => !t.passed && t.line)?.line ?? null;
      }
      return o.kind === "result" && !o.result.error;
    };
    const ready = () => setLoading(false);
    const ran = take(await judge({ prelude: [run.helpers], code: src, examples: run.must.tests }, ready), ["must"]);
    setLoading(false);
    if (ran && next.stages.must?.every((t) => t.passed)) {
      take(await judge({ prelude: [run.helpers], code: src, tests: run.hidden.tests, change_tests: taken ? run.surprise?.tests ?? "" : "", checks: run.checks }), ["hidden", "surprise"]);
    }
    setReport(next);
    setBusy(false);
    window.setTimeout(() => results.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }), 50);
    if (ran) {
      try {
        onRun(await prepApi.machineResult(run.id, { passed, code: src, seconds: used() }));
      } catch {
        setError("This result was not saved. Your code is still saved as you type.");
      }
    }
  };

  const finish = async () => {
    setBusy(true);
    await flush();
    try {
      onRun(await prepApi.finishMachine(run.id, used()));
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  };
  const openRequest = () => {
    setTaken(true);
    setTab("request");
    try {
      window.localStorage.setItem(seenKey(run.id), "1");
    } catch {
      /* it opens again after the next result */
    }
  };
  const allDone = full(run.results.must) && full(run.results.hidden) && full(run.results.surprise);

  return (
    <Shell
      bar={
        <>
          <button className="link-btn" onClick={() => void flush().then(onBack)}>
            <ArrowLeft size={14} aria-hidden /> Leave
          </button>
          <strong className="mc-title">{run.title}</strong>
          <span className="mc-clock" data-over={left < 0} role="timer" aria-live="off">
            <Timer size={15} aria-hidden /> {clock(left)} <small>{left >= 0 ? "left" : "over time"}</small>
          </span>
          <SaveNote state={state} />
          <button className="btn-secondary ex-btn" disabled={busy} onClick={() => setAsking(true)}>
            Finish
          </button>
          <button className="btn-primary ex-btn" disabled={busy} onClick={() => void test()} title="Ctrl or Cmd + Enter">
            {busy ? <LoaderCircle size={14} className="ex-spin" aria-hidden /> : <Play size={14} aria-hidden />} Run the tests
          </button>
        </>
      }
      left={
        <>
          <Tabs
            label="Brief and tests"
            open={tab}
            onOpen={setTab}
            tabs={[
              { id: "brief", name: "Brief" },
              { id: "tests", name: "Must-have tests" },
              ...(taken && run.surprise ? [{ id: "request" as const, name: "New request" }] : []),
            ]}
          />
          <div className="guide-body mc-brief" role="tabpanel">
            {tab === "brief" && md(run.brief)}
            {tab === "tests" && (
              <>
                <p>These run first. Small helpers such as new_shop() and expect() are at the end.</p>
                <CodeBlock code={run.must.tests.replace(/# == (.+) ==/g, "# $1")} lang="python" />
                <h3>Helpers</h3>
                <CodeBlock code={run.helpers} lang="python" />
              </>
            )}
            {tab === "request" && run.surprise && md(run.surprise.brief)}
          </div>
        </>
      }
      right={
        <>
          {asking && (
            <div className="mc-note" role="alertdialog" aria-label="Finish the build">
              <p>
                {allDone ? "Everything passes. " : "Not everything passes yet. "}
                Finishing stops the clock and freezes your code. Then come the review questions and a sample answer.
              </p>
              <button className="btn-primary ex-btn" disabled={busy} onClick={() => void finish()}>
                Finish now
              </button>
              <button className="btn-secondary ex-btn" onClick={() => setAsking(false)}>
                Keep building
              </button>
            </div>
          )}
          {run.surprise && !taken && (
            <div className="mc-note" role="status">
              <Megaphone size={16} aria-hidden />
              <p>The must-haves work. The interviewer has a new request for the same code.</p>
              <button className="btn-secondary ex-btn" onClick={openRequest}>
                Hear it
              </button>
            </div>
          )}
          <Suspense fallback={<div className="learn-loading">Loading the editor…</div>}>
            <CodeEditor value={code} onChange={change} onRun={() => void test()} errorLine={report?.line} label={`Your code for ${run.title}`} />
          </Suspense>
          <div ref={results} className="mc-results" aria-live="polite">
            {loading && (
              <p className="ex-loading">
                <LoaderCircle size={14} className="ex-spin" aria-hidden /> Loading Python for the first time. This takes a few seconds.
              </p>
            )}
            {error && <p className="prep-error">{error}</p>}
            {report?.stopped && (
              <div className="ex-result is-fail">
                <div className="ex-result-head">
                  <CircleX size={16} aria-hidden /> {report.stopped}
                </div>
              </div>
            )}
            <StageRows id="must" stage={run.must} tests={report?.stages.must} last={run.results.must} />
            {full(run.results.must) || report?.stages.hidden ? (
              <StageRows id="hidden" stage={run.hidden} tests={report?.stages.hidden} last={run.results.hidden} />
            ) : (
              <p className="mc-locked">
                <Lock size={13} aria-hidden /> Hidden scenarios run once every must-have passes.
              </p>
            )}
            {taken && run.surprise && <StageRows id="surprise" stage={run.surprise} tests={report?.stages.surprise} last={run.results.surprise} />}
            {report && report.advice.length > 0 && (
              <div className="mc-advice">
                <strong>About your design</strong> (does not change the result)
                <ul>
                  {report.advice.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
              </div>
            )}
            {report?.stdout && <Output text={report.stdout} />}
          </div>
        </>
      }
    />
  );
}

/** One stage: a line per feature, and the reason under each test that failed. */
function StageRows({ id, stage, tests, last }: { id: StageId; stage: MachineStage; tests?: JudgeTest[]; last?: { passed: number; total: number } }) {
  const by = Object.fromEntries((tests ?? []).map((t) => [t.name, t]));
  const total = stage.features.reduce((n, f) => n + f.tests.length, 0);
  const passed = tests ? tests.filter((t) => t.passed).length : last?.passed;
  return (
    <section className="mc-stage">
      <h3>
        {STAGE[id]} <span className="ex-tag">{passed === undefined ? `${total} tests` : `${passed} of ${total}`}</span>
      </h3>
      <ul className="mc-features">
        {stage.features.map((f) => {
          const mine = f.tests.map((t) => by[t]).filter(Boolean);
          const ok = mine.length === f.tests.length && mine.every((t) => t.passed);
          return (
            <li key={f.title} data-state={!mine.length ? "idle" : ok ? "pass" : "fail"}>
              <span className="mc-feature">
                {mine.length > 0 && (ok ? <CircleCheck size={14} aria-label="works" /> : <CircleX size={14} aria-label="not yet" />)} {f.title}
              </span>
              {!ok && mine.length > 0 && (
                <ul className="ex-tests">
                  {mine.filter((t) => !t.passed).map((t) => (
                    <TestRow key={t.name} t={t} />
                  ))}
                </ul>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function Review({ run, runs, onBack, onAgain, onOpen }: { run: MachineRun; runs: MachineOverview["runs"]; onBack: () => void; onAgain: () => void; onOpen: (id: string) => void }) {
  const [answers, setAnswers] = useState(run.answers);
  const [shown, setShown] = useState<Record<string, boolean>>(() => Object.fromEntries(Object.keys(run.answers).map((k) => [k, !!run.answers[k].trim()])));
  const [side, setSide] = useState<"yours" | "sample" | "why">("yours");
  const { state, push } = useAutosave((a: Record<string, string>) => prepApi.saveMachine(run.id, { answers: a }));
  const used = run.seconds ?? 0;
  const line = (s: StageId) => {
    const r = run.results[s];
    return r ? `${r.passed} of ${r.total}` : "not reached";
  };
  return (
    <Shell
      bar={
        <>
          <button className="link-btn" onClick={onBack}>
            <ArrowLeft size={14} aria-hidden /> Back
          </button>
          <strong className="mc-title">{run.title}: review</strong>
          <SaveNote state={state} />
          <button className="btn-secondary ex-btn" onClick={onAgain}>
            Build it again
          </button>
        </>
      }
      left={
        <div className="mc-review">
          <dl className="mc-score">
            <dt>{STAGE.must}</dt>
            <dd>
              {line("must")}
              {run.results.mustSeconds !== undefined && `, all working after ${clock(run.results.mustSeconds)}`}
            </dd>
            <dt>{STAGE.hidden}</dt>
            <dd>{line("hidden")}</dd>
            <dt>{STAGE.surprise}</dt>
            <dd>{line("surprise")}</dd>
            <dt>Time</dt>
            <dd>
              {clock(used)}
              {used > run.minutes * 60 && `, ${clock(used - run.minutes * 60)} over`}
            </dd>
            <dt>In your plan</dt>
            <dd>{run.confidence}</dd>
          </dl>
          <h2>Questions about your code</h2>
          <p className="today-note">In the real round, the next interviewer opens your file and asks these. Say the answer out loud first, then write the main points.</p>
          {run.review?.map((q, n) => (
            <section key={q.id} className="writeup-part">
              <label className="writeup-part-title" htmlFor={`review-${q.id}`}>
                {n + 1}. {q.ask}
              </label>
              <textarea
                id={`review-${q.id}`}
                className="writeup-text"
                rows={3}
                maxLength={4000}
                value={answers[q.id] ?? ""}
                onChange={(e) => {
                  const next = { ...answers, [q.id]: e.target.value };
                  setAnswers(next);
                  push(next);
                }}
              />
              {shown[q.id] ? (
                <p className="guide-tip">{q.look}</p>
              ) : (
                <button className="link-btn" disabled={!answers[q.id]?.trim()} onClick={() => setShown({ ...shown, [q.id]: true })}>
                  {answers[q.id]?.trim() ? "Show what a good answer says" : "Write an answer to see what a good one says"}
                </button>
              )}
            </section>
          ))}
          {runs.filter((r) => r.finished && r.id !== run.id).length > 0 && (
            <>
              <h2>Other runs</h2>
              <ul>
                {runs.filter((r) => r.finished && r.id !== run.id).map((r) => (
                  <li key={r.id}>
                    <button className="link-btn" onClick={() => onOpen(r.id)}>
                      {day(r.startedOn)}
                    </button>{" "}
                    {clock(r.seconds ?? 0)}, {r.confidence}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      }
      right={
        <>
          <Tabs
            label="Code"
            open={side}
            onOpen={setSide}
            tabs={[
              { id: "yours", name: "Your code" },
              { id: "sample", name: "Sample answer" },
              { id: "why", name: "Why it looks like that" },
            ]}
          />
          <div className="guide-body" role="tabpanel">
            {side === "yours" && (run.code.trim() ? <CodeBlock code={run.code} lang="python" /> : <p>You finished with an empty file.</p>)}
            {side === "sample" && (
              <>
                <p>One good answer, not the only one. Look for a class of yours that does the job of two here.</p>
                <CodeBlock code={run.sample?.code ?? ""} lang="python" />
              </>
            )}
            {side === "why" && md(run.sample?.notes ?? "")}
          </div>
        </>
      }
    />
  );
}
