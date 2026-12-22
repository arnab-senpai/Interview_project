import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { ArrowLeft, ArrowRight, BookOpen, CircleCheck, CircleX, Copy, ExternalLink, Lightbulb, LoaderCircle, Play, RotateCcw, ShieldAlert, SquarePen, Ticket, Zap } from "lucide-react";
import { toast } from "sonner";
import {
  buildApi,
  type BreakReport,
  type BuildModule,
  type Progress,
  type SettingRow,
  type Sprint,
  type StepData,
  type StepId,
  type Task,
  type TextFieldSpec,
  type Word,
} from "../../api/build";
import { renderInline, renderMarkdown } from "../../utils/markdown";
import CodeBlock from "../CodeBlock";
import CodeEditor from "../exercise/CodeEditor";
import { Results } from "../exercise/ExerciseJudge";
import { callPython, judge, pythonLoaded, type JudgeOutcome } from "../exercise/judgeClient";
import { FailureReport, SpeedReport, meetsTargets, ms } from "./FailureReport";
import { RunTimeline } from "./RunTimeline";
import { CompareBars, StoryScene } from "./StoryScene";

const STEP_LABEL: Record<StepId, string> = {
  ticket: "The ticket",
  learn: "Why it happened",
  "sprint-1": "Sprint 1: make it work",
  "sprint-2": "Sprint 2: make it survive",
  "sprint-3": "Sprint 3: make it fast",
  decide: "Decide and write it down",
  work: "Use it at work",
};

const md = (text: string) => renderMarkdown(text, { code: (code, lang, key) => <CodeBlock key={key} code={code} lang={lang} /> });

/** A lesson: Markdown whose ```scene, ```bars and ```task blocks place the pictures and the small things to build. */
function Lesson({ module, text }: { module: BuildModule; text: string }) {
  const body = useMemo(
    () =>
      renderMarkdown(text, {
        code: (code, lang, key) => {
          const id = code.trim();
          const scene = lang === "scene" && module.pictures.scenes.find((s) => s.id === id);
          if (scene) return <StoryScene key={key} spec={scene} />;
          const bars = lang === "bars" && module.pictures.bars.find((b) => b.id === id);
          if (bars) return <CompareBars key={key} spec={bars} />;
          if (lang === "task") return <TaskCard key={key} id={id} />;
          return <CodeBlock key={key} code={code} lang={lang} />;
        },
      }),
    [module, text],
  );
  return <div className="build-prose build-lesson">{body}</div>;
}

type TaskState = "done" | "failed" | "open";

/** What the task cards inside a sprint's lesson need to know. The lesson itself is only rendered once. */
const Tasks = createContext<{ tasks: Task[]; state: Record<string, TaskState>; onBuild: (() => void) | null }>({ tasks: [], state: {}, onBuild: null });

function TaskCard({ id }: { id: string }) {
  const { tasks, state, onBuild } = useContext(Tasks);
  const [hints, setHints] = useState(0);
  const task = tasks.find((t) => t.id === id);
  if (!task) return null;
  const done = state[id] === "done";
  return (
    <section className="build-task" data-state={state[id]} aria-label={`Your turn: ${task.title}`}>
      <span className="build-kicker">
        {done ? <CircleCheck size={14} aria-hidden /> : <SquarePen size={14} aria-hidden />} Your turn · step {tasks.indexOf(task) + 1} of {tasks.length}
        {done && ", done"}
      </span>
      <h4>{task.title}</h4>
      <div className="build-prose">{md(task.body)}</div>
      <div className="build-hints">
        {task.hints.slice(0, hints).map((h) => (
          <p key={h}>
            <Lightbulb size={14} aria-hidden /> <span>{renderInline(h)}</span>
          </p>
        ))}
        {hints < task.hints.length && (
          <button className="link-btn" onClick={() => setHints(hints + 1)}>
            {hints ? "Another hint" : "Give me a hint"}
          </button>
        )}
      </div>
      {onBuild && (
        <button className="btn-secondary ex-btn build-to-code" onClick={onBuild}>
          Open my code <ArrowRight size={14} aria-hidden />
        </button>
      )}
    </section>
  );
}

/**
 * The lesson and the thing it talks about, in one window, each scrolling on its own.
 * Where there's no room for both, a switch at the top shows one at a time; both keep their place.
 */
function SideBySide({ label, view, onView, left, right, leftRef }: { label: string; view: Side; onView: (v: Side) => void; left: ReactNode; right: ReactNode; leftRef?: RefObject<HTMLDivElement> }) {
  return (
    <div className="build-split" data-view={view}>
      <div className="build-switch" role="group" aria-label="Show">
        <button aria-pressed={view === "lesson"} onClick={() => onView("lesson")}>
          Lesson
        </button>
        <button aria-pressed={view === "work"} onClick={() => onView("work")}>
          {label}
        </button>
      </div>
      <div className="build-text" ref={leftRef}>
        {left}
      </div>
      <div className="build-work">{right}</div>
    </div>
  );
}
type Side = "lesson" | "work";

/** One line per task under the editor. Only the first open one explains itself, so there is one thing to fix. */
function TaskResults({ tasks, state, outcome }: { tasks: Task[]; state: Record<string, TaskState>; outcome: JudgeOutcome }) {
  if (outcome.kind !== "result" || outcome.result.error) return <Results outcome={outcome} mode="submit" stage="base" total={0} />;
  const open = tasks.find((t) => state[t.id] !== "done");
  const failed = open && outcome.result.tests.find((t) => !t.passed && open.tests.includes(t.name));
  return (
    <section className="build-checks" role="status">
      <ol>
        {tasks.map((t) => (
          <li key={t.id} data-state={state[t.id] === "done" ? "done" : t === open ? "now" : "later"}>
            {state[t.id] === "done" ? <CircleCheck size={16} aria-label="Done:" /> : <span className="lab-radio" aria-hidden />}
            <div>
              <strong>{t.title}</strong>
              {t === open && failed && (
                <>
                  <p>Checked: {failed.description}</p>
                  <p className="build-checks-why">
                    {failed.message}
                    {failed.line ? ` (line ${failed.line})` : ""}
                  </p>
                </>
              )}
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** The class or method the checks need and the code doesn't have, such as after pasting a lesson's example. */
function missingPart(module: BuildModule, code: string): string | null {
  if (!new RegExp(`^class\\s+${module.entry}\\b`, "m").test(code)) return module.entry;
  // The first sprint's starting code holds the methods that every sprint calls.
  const methods = [...module.sprints[0].start.matchAll(/^ +def (\w+)/gm)].map((m) => m[1]);
  return methods.find((name) => !new RegExp(`^\\s+def\\s+${name}\\b`, "m").test(code)) ?? null;
}

function MissingPart({ module, part, code, restore, onRestore }: { module: BuildModule; part: string; code: string; restore: string; onRestore: () => void }) {
  const example = [...code.matchAll(/^(?:class|def)\s+(\w+)/gm)].map((m) => m[1]).find((name) => module.pictures.scenes.some((s) => new RegExp(`^(class|def) ${name}\\b`, "m").test(s.code)));
  return (
    <div className="ex-result is-fail build-missing" role="status">
      <div className="ex-result-head">
        <CircleX size={16} aria-hidden /> Your code has no {part === module.entry ? "class" : "method"} named {part}
      </div>
      <p className="ex-result-note">
        {example && (
          <>
            <code>{example}</code> is the lesson's example, there to read.{" "}
          </>
        )}
        The checks run your own store, so they need {part === module.entry ? "a class" : "a method"} named exactly <code>{part}</code>. If you renamed it, change the name back. If it's gone, bring back {restore} and write your lines there.
      </p>
      <button className="btn-secondary ex-btn" onClick={onRestore}>
        <RotateCcw size={14} aria-hidden /> Bring back {restore}
      </button>
    </div>
  );
}

function Words({ words }: { words: Word[] }) {
  return (
    <section className="build-card build-words">
      <h3>Words to keep</h3>
      <dl>
        {words.map((w) => (
          <div key={w.term}>
            <dt>{w.term}</dt>
            <dd>{renderInline(w.meaning)}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

interface StepProps {
  module: BuildModule;
  progress: Progress;
  data: StepData;
  done: boolean;
  save: (data: StepData, done?: boolean) => void;
  onNext: () => void;
}

export default function ModuleView({
  moduleId,
  step: wanted,
  onStep,
  onBack,
  onOpenGuide,
}: {
  moduleId: string;
  step?: string;
  onStep: (step: StepId) => void;
  onBack: () => void;
  onOpenGuide: (id: string) => void;
}) {
  const [module, setModule] = useState<BuildModule | null>(null);
  const [progress, setProgress] = useState<Progress>({});
  const [error, setError] = useState<string | null>(null);
  const [unsaved, setUnsaved] = useState(false);
  const pane = useRef<HTMLDivElement>(null);
  const timers = useRef<Partial<Record<StepId, number>>>({});
  const pending = useRef<Partial<Record<StepId, { data: StepData; done: boolean }>>>({});

  useEffect(() => {
    let live = true;
    buildApi.module(moduleId).then(
      (r) => {
        if (!live) return;
        setModule(r.module);
        setProgress(r.progress);
      },
      (e) => live && setError(String(e?.message ?? e)),
    );
    return () => {
      live = false;
    };
  }, [moduleId]);

  const send = useCallback(
    (step: StepId) => {
      const p = pending.current[step];
      window.clearTimeout(timers.current[step]);
      if (!p) return;
      delete pending.current[step];
      buildApi.saveStep(moduleId, step, p.data, p.done).then(
        () => setUnsaved(Object.keys(pending.current).length > 0),
        () => {
          // Keep it for the next save, unless something newer is already waiting.
          pending.current[step] ??= p;
          setUnsaved(true);
        },
      );
    },
    [moduleId],
  );

  // Leaving the module sends whatever the typing delay was still holding.
  useEffect(() => () => (Object.keys(pending.current) as StepId[]).forEach(send), [send]);

  if (error) {
    return (
      <div className="library-body library-empty">
        Couldn't load this module: {error}{" "}
        <button className="link-btn" onClick={onBack}>
          Back to the course
        </button>
      </div>
    );
  }
  if (!module) return <div className="library-body library-empty">Loading…</div>;

  const firstOpen = module.steps.find((s) => !progress[s]?.doneAt);
  const step: StepId = module.steps.find((s) => s === wanted) ?? firstOpen ?? "ticket";
  const index = module.steps.indexOf(step);
  const doneCount = module.steps.filter((s) => progress[s]?.doneAt).length;

  const save = (data: StepData, done = false) => {
    setProgress((p) => ({ ...p, [step]: { data, doneAt: p[step]?.doneAt ?? (done ? new Date().toISOString() : null) } }));
    pending.current[step] = { data, done: done || !!pending.current[step]?.done };
    window.clearTimeout(timers.current[step]);
    if (done) send(step);
    else timers.current[step] = window.setTimeout(() => send(step), 800);
  };
  const go = (s: StepId) => {
    onStep(s);
    pane.current?.scrollTo({ top: 0 });
  };
  const props: StepProps = {
    module,
    progress,
    data: progress[step]?.data ?? {},
    done: !!progress[step]?.doneAt,
    save,
    onNext: () => go(module.steps[Math.min(index + 1, module.steps.length - 1)]),
  };
  const sprint = module.sprints.find((s) => s.id === step);
  return (
    <div className="build-shell">
      <nav className="build-rail" aria-label="Steps in this module">
        <button className="link-btn build-back" onClick={onBack}>
          <ArrowLeft size={13} aria-hidden /> All modules
        </button>
        <h1>{module.title}</h1>
        <div className="build-progress" role="progressbar" aria-valuemin={0} aria-valuemax={module.steps.length} aria-valuenow={doneCount} aria-label="Steps done">
          <span style={{ width: `${(doneCount / module.steps.length) * 100}%` }} />
        </div>
        <ol>
          {module.steps.map((s, i) => (
            <li key={s}>
              <button aria-current={s === step ? "step" : undefined} onClick={() => go(s)} data-done={!!progress[s]?.doneAt}>
                <span className="build-n">{progress[s]?.doneAt ? <CircleCheck size={15} aria-label="done" /> : i + 1}</span>
                <span>{STEP_LABEL[s]}</span>
              </button>
            </li>
          ))}
        </ol>
        {unsaved && <p className="build-unsaved">Not saved yet. Your next change tries again.</p>}
      </nav>
      <div className="build-pane" ref={pane} key={step}>
        {step === "ticket" && <TicketStep {...props} />}
        {step === "learn" && <LearnStep {...props} />}
        {sprint && <SprintStep {...props} sprint={sprint} />}
        {step === "decide" && <DecideStep {...props} />}
        {step === "work" && <WorkStep {...props} onOpenGuide={onOpenGuide} allDone={doneCount === module.steps.length} missing={module.steps.filter((s) => !progress[s]?.doneAt)} onStep={go} />}
      </div>
    </div>
  );
}

/** Runs one function of the failure rig on some code. */
function useRig<T>(module: BuildModule) {
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const run = useCallback(
    async (code: string, fn: string, args: unknown[] = []): Promise<T | null> => {
      setBusy(true);
      setProblem(null);
      setLoading(!pythonLoaded());
      const out = await callPython<T>({ prelude: [module.kit, module.rig], code, function: fn, args: [`@${module.entry}`, ...args] }, () => setLoading(false));
      setLoading(false);
      setBusy(false);
      if (out.kind === "timeout") setProblem(`Stopped after ${out.seconds} seconds. Look for a loop that never ends.`);
      else if (out.kind === "failed") setProblem(`${out.message}. Reload the page and try again.`);
      else if (out.result.error) setProblem(`${out.result.error.message}${out.result.error.line ? ` (line ${out.result.error.line})` : ""}`);
      else return out.result.value;
      return null;
    },
    [module],
  );
  return { run, busy, loading, problem, setProblem };
}

function LoadingPython() {
  return (
    <div className="ex-loading" role="status">
      <LoaderCircle size={14} className="ex-spin" aria-hidden /> Loading Python for the first time. This takes a few seconds.
    </div>
  );
}

function Problem({ text }: { text: string }) {
  return (
    <div className="ex-result is-fail" role="alert">
      <div className="ex-result-head">
        <CircleX size={16} aria-hidden /> Your code stopped with an error
      </div>
      <div className="ex-test-msg">{text}</div>
    </div>
  );
}

function NextButton({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <button className="btn-primary build-next" onClick={onClick}>
      {label} <ArrowRight size={15} aria-hidden />
    </button>
  );
}

function TicketStep({ module, data, done, save, onNext }: StepProps) {
  const t = module.ticket;
  return (
    <div className="build-read">
      <article className="build-card build-mail">
        <span className="build-kicker">
          <Ticket size={13} aria-hidden /> Ticket · {t.from}
        </span>
        <h2>{t.title}</h2>
        <div className="build-prose">{md(t.body)}</div>
      </article>
      <h3>What happened</h3>
      <Lesson module={module} text={t.story} />
      <section className="build-card">
        <h3>By the end of this module</h3>
        <ul className="build-list">
          {t.done.map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
      </section>
      <NextButton
        label="Show me why it happened"
        onClick={() => {
          if (!done) save(data, true);
          onNext();
        }}
      />
    </div>
  );
}

function LearnStep({ module, data, done, save, onNext }: StepProps) {
  const l = module.learn;
  const [report, setReport] = useState<BreakReport | null>(null);
  const rig = useRig<BreakReport>(module);
  const { run } = rig;
  const [view, setView] = useState<Side>("lesson");
  const code = module.ticket.code;
  useEffect(() => {
    let live = true;
    run(code, "break_it").then((r) => live && r && setReport(r));
    return () => {
      live = false;
    };
  }, [run, code]);
  const pick = data.pick;
  return (
    <SideBySide
      label="Run it"
      view={view}
      onView={setView}
      right={
        <>
          <div className="ex-toolbar">
            <span className="ex-toolbar-label">
              Run it <span className="ex-tag">Python</span>
            </span>
          </div>
          {rig.loading && <LoadingPython />}
          {rig.problem && <Problem text={rig.problem} />}
          {report && <RunTimeline steps={report.timeline} title="The code from that night" code={code} />}
        </>
      }
      left={
        <>
      <span className="build-kicker">
        <BookOpen size={13} aria-hidden /> Lesson
      </span>
      <h2>{l.title}</h2>
      <p className="build-goal">{l.goal}</p>
      <Lesson module={module} text={l.body} />
      <h3>Watch it run</h3>
      <div className="build-prose">{md(l.runIntro)}</div>
      <button className="btn-secondary ex-btn build-to-code" onClick={() => setView("work")}>
        Open the running code <ArrowRight size={14} aria-hidden />
      </button>
      <h3>Does it make sense?</h3>
      <p className="build-p">This isn't scored. Pick an answer to read why, and try as many as you like.</p>
      <p className="lab-q">{l.check.question}</p>
      {l.check.options.map((o, i) => {
        const picked = pick === i;
        return (
          <div key={o.text} className="lab-option-wrap">
            <button className="lab-option" aria-pressed={picked} data-state={picked ? (o.correct ? "right" : "near") : undefined} onClick={() => save({ ...data, pick: i })}>
              {picked && o.correct ? <CircleCheck size={15} aria-label="right" /> : <span className="lab-radio" aria-hidden />}
              <span>{renderInline(o.text)}</span>
            </button>
            {picked && <p className="lab-why">{renderInline(o.why)}</p>}
          </div>
        );
      })}
      <h3>The plan</h3>
      <p className="build-p">{l.plan.intro}</p>
      <ol className="build-plan">
        {l.plan.steps.map((s) => (
          <li key={s.sprint}>
            <strong>{module.sprints.find((x) => x.id === s.sprint)?.title}</strong>
            <span>{s.text}</span>
          </li>
        ))}
      </ol>
      <Words words={l.words} />
      <NextButton
        label="Start sprint 1"
        onClick={() => {
          if (!done) save(data, true);
          onNext();
        }}
      />
        </>
      }
    />
  );
}

function SprintStep({ module, progress, data, done, save, onNext, sprint }: StepProps & { sprint: Sprint }) {
  const before = module.sprints[module.sprints.indexOf(sprint) - 1];
  // Sprint 3 changes the store from sprint 2, so it opens with the learner's own version when there is one.
  const own = sprint.expect === "fast" && before ? progress[before.id]?.data.passedCode : undefined;
  const [code, setCode] = useState(data.code ?? own ?? sprint.start);
  const [tests, setTests] = useState<JudgeOutcome | null>(null);
  const [judged, setJudged] = useState(""); // the code behind the test results
  const [checked, setChecked] = useState<string | null>(null); // the code the tests passed on
  const [report, setReport] = useState<BreakReport | null>(null);
  const [ran, setRan] = useState(""); // the code behind the report
  const [checking, setChecking] = useState(false);
  const [loading, setLoading] = useState(false);
  const [view, setView] = useState<Side>("lesson");
  const lesson = useRef<HTMLDivElement>(null);
  const rig = useRig<BreakReport>(module);
  const results = useRef<HTMLDivElement>(null);
  const latest = useRef(data);
  latest.current = data;

  const change = (v: string) => {
    if (v === code) return;
    setCode(v);
    save({ ...latest.current, code: v });
  };
  const replace = (v: string) => {
    if (code.trim() !== v.trim() && !window.confirm("Replace the code in the editor?")) return;
    change(v);
    setTests(null);
    setReport(null);
  };

  const check = async () => {
    if (checking || rig.busy) return;
    setChecking(true);
    setReport(null);
    rig.setProblem(null);
    setLoading(!pythonLoaded());
    const outcome = await judge({ prelude: [module.kit], code, tests: sprint.tests }, () => setLoading(false));
    setLoading(false);
    setChecking(false);
    setTests(outcome);
    setJudged(code);
    setChecked(outcome.kind === "result" && outcome.result.ok ? code : null);
  };

  const state = useMemo(() => {
    const passed = new Set(tests?.kind === "result" ? tests.result.tests.filter((t) => t.passed).map((t) => t.name) : []);
    const ran = tests?.kind === "result" && !tests.result.error;
    return Object.fromEntries(sprint.tasks.map((t): [string, TaskState] => [t.id, t.tests.every((n) => passed.has(n)) ? "done" : ran ? "failed" : "open"]));
  }, [tests, sprint]);

  // Someone who comes back with code sees which steps it already passes, and lands on the first open one.
  const returning = useRef(data.code != null);
  useEffect(() => {
    if (returning.current) void check();
    // Once, when the sprint opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (!returning.current || tests?.kind !== "result") return;
    returning.current = false;
    if (lesson.current?.scrollTop === 0) lesson.current.querySelector('.build-task:not([data-state="done"])')?.scrollIntoView({ block: "center" });
  }, [tests]);

  const cut = async () => {
    const r = await rig.run(code, "break_it", [sprint.expect !== "loses"]);
    if (!r) return;
    setReport(r);
    setRan(code);
    const good =
      sprint.expect === "loses" ? r.failures.confirmed > 0 : r.failures.survived && (sprint.expect === "survives" || (!!r.speed && meetsTargets(r.speed, module.targets)));
    if (good) save({ ...latest.current, code, passedCode: code }, true);
    window.setTimeout(() => results.current?.scrollIntoView({ block: "start", behavior: "smooth" }), 60);
  };

  const ready = checked === code;
  const missing = tests?.kind === "result" && !tests.result.ok ? missingPart(module, judged) : null;
  const openTask = sprint.tasks.find((t) => state[t.id] !== "done");
  const openTests = openTask?.tests ?? [];
  const errorLine = tests?.kind === "result" ? tests.result.error?.line ?? tests.result.tests.find((x) => !x.passed && x.line && openTests.includes(x.name))?.line ?? null : null;
  const f = report?.failures;
  const good = !!f && (sprint.expect === "loses" ? f.confirmed > 0 : f.survived && (sprint.expect === "survives" || (!!report?.speed && meetsTargets(report.speed, module.targets))));
  const nextLabel = sprint.id === "sprint-3" ? "Write down the decision" : `Go to sprint ${Number(sprint.id.slice(-1)) + 1}`;
  const shared = useMemo(() => ({ tasks: sprint.tasks, state, onBuild: () => setView("work") }), [sprint, state]);
  const left = (
    <>
      <span className="build-kicker">Sprint {sprint.id.slice(-1)} of 3</span>
      <h2>{sprint.title}</h2>
      <p className="build-goal">{sprint.goal}</p>
      <Tasks.Provider value={shared}>
        <Lesson module={module} text={sprint.learn} />
      </Tasks.Provider>
      <Words words={sprint.words} />
      <details
        className="ex-examples"
        onToggle={(e) => {
          if (e.currentTarget.open && !latest.current.sawAnswer) save({ ...latest.current, sawAnswer: true });
        }}
      >
        <summary>Show one good answer</summary>
        <p className="build-meta">Reading it is fine. Then close it and write your own.</p>
        <CodeBlock code={sprint.answer.trim()} lang="python" />
      </details>
      <details className="ex-examples">
        <summary>What Disk and checksum do</summary>
        <CodeBlock code={module.kit.trim()} lang="python" />
      </details>
    </>
  );
  const right = (
    <>
        <div className="ex-toolbar">
          <span className="ex-toolbar-label">
            Your code <span className="ex-tag">Python</span>
            {done && (
              <span className="ex-badge">
                <CircleCheck size={13} aria-hidden /> Done
              </span>
            )}
          </span>
          <span className="ex-toolbar-actions">
            <button className="btn-secondary ex-btn" onClick={() => replace(sprint.start)}>
              <RotateCcw size={14} aria-hidden /> Starting code
            </button>
            {own && (
              <button className="btn-secondary ex-btn" onClick={() => replace(own)}>
                My sprint 2 code
              </button>
            )}
          </span>
        </div>
        <CodeEditor value={code} onChange={change} onRun={check} onSubmit={() => (ready ? cut() : check())} errorLine={errorLine} label={`Your code for ${sprint.title}`} />
        <div className="build-run">
          <button className={ready ? "btn-secondary ex-btn" : "btn-primary ex-btn"} onClick={check} disabled={checking || rig.busy}>
            {checking ? <LoaderCircle size={14} className="ex-spin" aria-hidden /> : <Play size={14} aria-hidden />} Check my code
          </button>
          <button className={ready ? "btn-primary ex-btn" : "btn-secondary ex-btn"} onClick={cut} disabled={!ready || checking || rig.busy}>
            {rig.busy ? <LoaderCircle size={14} className="ex-spin" aria-hidden /> : <Zap size={14} aria-hidden />} Cut the power 1,000 times
          </button>
          <span className="ex-keys">
            {ready ? "Every step works. Now break it." : openTask ? `Check after each step. The power cuts unlock after all ${sprint.tasks.length}.` : "The code changed. Check it again."}
          </span>
        </div>
        {(loading || rig.loading) && <LoadingPython />}
        {rig.problem && <Problem text={rig.problem} />}
        {missing && <MissingPart module={module} part={missing} code={judged} restore={own ? "my sprint 2 code" : "the starting code"} onRestore={() => replace(own ?? sprint.start)} />}
        {tests && !missing && !report && !rig.problem && <TaskResults tasks={sprint.tasks} state={state} outcome={tests} />}
        <div ref={results} className="build-results">
          {report && (
            <>
              <FailureReport f={report.failures} />
              {report.speed && report.failures.confirmed > 0 && <SpeedReport s={report.speed} t={module.targets} />}
              <RunTimeline steps={report.timeline} title="Your code, step by step" code={ran} />
            </>
          )}
          {good && (
            <section className="build-card build-after">
              <h3>{sprint.expect === "loses" && f?.survived ? "Your first version already survives" : "What just happened"}</h3>
              {sprint.expect === "loses" && f?.survived ? (
                <p className="build-p">Nothing was lost, which is unusual for a first version. Sprint 2 makes sure you can explain why.</p>
              ) : (
                <div className="build-prose">{md(sprint.after)}</div>
              )}
            </section>
          )}
          {(good || done) && <NextButton label={nextLabel} onClick={onNext} />}
        </div>
    </>
  );
  return <SideBySide label="Your code" view={view} onView={setView} left={left} right={right} leftRef={lesson} />;
}

function Fields({ fields, text, onChange }: { fields: TextFieldSpec[]; text: Record<string, string>; onChange: (t: Record<string, string>) => void }) {
  return (
    <>
      {fields.map((f) => (
        <label key={f.id} className="build-field">
          <strong>{f.label}</strong>
          <span>{f.hint}</span>
          <textarea className="chapter-textarea" maxLength={4000} value={text[f.id] ?? ""} onChange={(e) => onChange({ ...text, [f.id]: e.target.value })} />
        </label>
      ))}
    </>
  );
}

const filled = (fields: TextFieldSpec[], text: Record<string, string>) => fields.every((f) => (text[f.id] ?? "").trim().length > 0);

function DecideStep({ module, progress, data, done, save, onNext }: StepProps) {
  const d = module.decide;
  const mine = progress["sprint-3"]?.data.passedCode;
  const [rows, setRows] = useState<SettingRow[] | null>(null);
  const rig = useRig<SettingRow[]>(module);
  const { run } = rig;
  const source = mine ?? module.sprints[2].answer;
  useEffect(() => {
    let live = true;
    run(source, "settings", [d.settings]).then((r) => live && r && setRows(r));
    return () => {
      live = false;
    };
  }, [run, source, d.settings]);
  const text = data.text ?? {};
  const complete = filled(d.fields, text);
  return (
    <div className="build-read">
      <span className="build-kicker">Decide</span>
      <h2>Write down the decision</h2>
      <div className="build-prose">{md(d.intro)}</div>
      {!mine && <p className="build-warn">You haven't finished sprint 3 yet, so these numbers come from our example answer.</p>}
      {rig.loading && <LoadingPython />}
      {rig.problem && <Problem text={rig.problem} />}
      {rows && (
        <div className="build-table">
          <table>
            <thead>
              <tr>
                <th scope="col">Setting</th>
                <th scope="col">Orders a second, flat out</th>
                <th scope="col">Wait at a normal dinner</th>
                <th scope="col">Wait in a flash sale</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={`${r.batch}-${r.maxWaitMs}`}>
                  <th scope="row">
                    BATCH {r.batch}, MAX_WAIT_MS {r.maxWaitMs}
                  </th>
                  <td>{r.perSecond.toLocaleString("en-IN")}</td>
                  <td>{ms(r.quietMs)}</td>
                  <td>{ms(r.saleMs)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="bf-note">Waits are what 99 of 100 customers get. A normal dinner is 21 orders a second and the sale is 1,500. All four settings lose nothing.</p>
        </div>
      )}
      <Fields fields={d.fields} text={text} onChange={(t) => save({ ...data, text: t })} />
      <details className="ex-examples">
        <summary>Show an example note</summary>
        <div className="build-card build-prose">{md(d.example)}</div>
      </details>
      {done ? (
        <NextButton label="Use it at work" onClick={onNext} />
      ) : (
        <button
          className="btn-primary build-next"
          disabled={!complete}
          onClick={() => {
            save(data, true);
            onNext();
          }}
        >
          {complete ? "Save the decision and continue" : "Fill in every box to continue"} <ArrowRight size={15} aria-hidden />
        </button>
      )}
    </div>
  );
}

function noteMarkdown(module: BuildModule, progress: Progress): string {
  const part = (title: string, fields: TextFieldSpec[], text: Record<string, string> = {}) =>
    [`# ${title}`, ...fields.map((f) => `## ${f.label}\n\n${(text[f.id] ?? "").trim() || "(empty)"}`)].join("\n\n");
  return [part(`Decision: ${module.title}`, module.decide.fields, progress.decide?.data.text), part("My own system", module.work.questions, progress.work?.data.text)].join("\n\n");
}

function WorkStep({
  module,
  progress,
  data,
  done,
  save,
  allDone,
  missing,
  onStep,
  onOpenGuide,
}: StepProps & { allDone: boolean; missing: StepId[]; onStep: (s: StepId) => void; onOpenGuide: (id: string) => void }) {
  const w = module.work;
  const text = data.text ?? {};
  const complete = filled(w.questions, text);
  const finish = useRef<HTMLElement>(null);
  const copy = () =>
    navigator.clipboard.writeText(noteMarkdown(module, progress)).then(
      () => toast.success("Copied as Markdown"),
      () => toast.error("Your browser blocked copying"),
    );
  return (
    <div className="build-read">
      <span className="build-kicker">At your job</span>
      <h2>Three questions about a real system</h2>
      <div className="build-prose">{md(w.intro)}</div>
      <p className="build-warn">
        <ShieldAlert size={15} aria-hidden /> <span>{w.warning}</span>
      </p>
      <Fields fields={w.questions} text={text} onChange={(t) => save({ ...data, text: t })} />
      <h3>Where to look</h3>
      <ul className="build-look">
        {w.look.map((l) => (
          <li key={l.system}>
            <strong>{l.system}</strong> <code>{l.setting}</code>
            <p>{renderInline(l.text)}</p>
            <a href={l.url} target="_blank" rel="noreferrer">
              Read the documentation <ExternalLink size={12} aria-hidden />
            </a>
          </li>
        ))}
      </ul>
      {!done && (
        <button
          className="btn-primary build-next"
          disabled={!complete}
          onClick={() => {
            save(data, true);
            window.setTimeout(() => finish.current?.scrollIntoView({ block: "start", behavior: "smooth" }), 60);
          }}
        >
          {complete ? "Finish the module" : "Answer all three to finish"}
        </button>
      )}
      {done && !allDone && (
        <section className="build-card" ref={finish}>
          <h3>Almost there</h3>
          <p className="build-p">These steps are still open:</p>
          <ul className="build-list">
            {missing.map((s) => (
              <li key={s}>
                <button className="link-btn" onClick={() => onStep(s)}>
                  {STEP_LABEL[s]}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {allDone && (
        <section className="build-card build-finish" ref={finish}>
          <span className="build-kicker">
            <CircleCheck size={14} aria-hidden /> Module finished
          </span>
          <h2>You closed the ticket</h2>
          <p className="build-p">You can now:</p>
          <ul className="build-list">
            {module.next.canDo.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
          <button className="btn-primary ex-btn" onClick={copy}>
            <Copy size={14} aria-hidden /> Copy my decision and answers
          </button>
          <h3>If you want more</h3>
          <p className="build-p">
            <button className="link-btn" onClick={() => onOpenGuide(module.next.reading.guide)}>
              Read a real case
            </button>{" "}
            {module.next.reading.why}
          </p>
          <p className="build-p">
            <button className="link-btn" onClick={() => onOpenGuide(module.next.lesson.guide)}>
              Open the related lesson
            </button>{" "}
            {module.next.lesson.why}
          </p>
        </section>
      )}
    </div>
  );
}
