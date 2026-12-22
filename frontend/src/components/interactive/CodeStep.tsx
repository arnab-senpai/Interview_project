import { useEffect, useMemo, useRef, useState } from "react";
import { CircleCheck, CircleX, LoaderCircle, Play, RotateCcw, ThumbsUp, Timer, TriangleAlert } from "lucide-react";
import type { CallRecording, LineRecording, Watch } from "../../api/interactive";
import { renderInline } from "../../utils/markdown";
import { LoadingPython, NextButton, SideBySide, TaskResults, Tasks, Words, md, type Side, type TaskState } from "../build/LessonParts";
import CodeBlock from "../CodeBlock";
import CodeEditor from "../exercise/CodeEditor";
import { Results } from "../exercise/ExerciseJudge";
import { callPython, judge, pythonLoaded, type JudgeFinding, type JudgeOutcome } from "../exercise/judgeClient";
import { LessonText } from "./LessonText";
import { Replay } from "./Replay";
import { text } from "./values";
import type { StepProps } from "./InteractiveLesson";
import { clockText, useClock } from "./useClock";

type Recording = LineRecording | CallRecording;

/** Functions and classes the starting code has and this code doesn't, such as after pasting the lesson's example. */
function missingNames(start: string, code: string): string[] {
  const names = (src: string) => [...src.matchAll(/^(?:def|class)\s+(\w+)/gm)].map((m) => m[1]);
  const have = new Set(names(code));
  return names(start).filter((n) => !have.has(n));
}

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

/** A lesson beside an editor (kind code), or one problem against the clock with no help (kind solo). */
export function CodeStep({ lesson, scenes, step, progress, data, done, save, onNext, nextLabel, finale }: StepProps) {
  const solo = step.kind === "solo";
  // A change request opens with the learner's own code from the step before, when that step is finished.
  const own = step.buildsOn ? progress[step.buildsOn]?.data.passedCode : undefined;
  const start = own ?? step.start;
  const [code, setCode] = useState(data.code ?? start);
  const [outcome, setOutcome] = useState<JudgeOutcome | null>(null);
  const [judged, setJudged] = useState("");
  const [checking, setChecking] = useState(false);
  const [loading, setLoading] = useState(false);
  const [view, setView] = useState<Side>("lesson");
  const latest = useRef(data);
  latest.current = data;
  const startedAt = data.startedAt ?? null;
  const elapsed = useClock(startedAt, solo && !done);

  const change = (v: string) => {
    if (v === code) return;
    setCode(v);
    save({ ...latest.current, code: v });
  };
  const restart = () => {
    if (code.trim() !== start.trim() && !window.confirm("Replace the code in the editor?")) return;
    change(start);
    setOutcome(null);
  };

  const check = async () => {
    if (checking) return;
    setChecking(true);
    setLoading(!pythonLoaded());
    const tests = step.buildsOn ? { change_tests: step.tests, base_code: start } : { tests: step.tests };
    const out = await judge({ prelude: [step.kit], code, checks: step.checks, ...tests }, () => setLoading(false));
    setLoading(false);
    setChecking(false);
    setOutcome(out);
    setJudged(code);
    if (out.kind === "result" && out.result.ok) {
      const took = solo && startedAt && !done ? { tookSeconds: Math.floor((Date.now() - startedAt) / 1000) } : {};
      save({ ...latest.current, code, passedCode: code, ...took }, true);
    }
  };

  const result = outcome?.kind === "result" ? outcome.result : null;
  const state = useMemo(() => {
    const passed = new Set(result?.tests.filter((t) => t.passed).map((t) => t.name));
    const ran = !!result && !result.error;
    return Object.fromEntries(step.tasks.map((t): [string, TaskState] => [t.id, t.tests.every((n) => passed.has(n)) ? "done" : ran ? "failed" : "open"]));
  }, [result, step]);

  // Someone who comes back with code sees which tasks it already passes.
  const returning = useRef(data.code != null && !solo);
  useEffect(() => {
    if (returning.current) void check();
    // Once, when the step opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const shared = useMemo(() => ({ tasks: step.tasks, state, onBuild: () => setView("work") }), [step, state]);
  const missing = result && !result.ok && result.error?.kind !== "syntax" && !solo ? missingNames(start, judged) : [];
  const openTask = step.tasks.find((t) => state[t.id] !== "done");
  const failing = result?.tests.find((t) => !t.passed && t.line && (solo || openTask?.tests.includes(t.name)));
  const errorLine = judged === code ? result?.error?.line ?? failing?.line ?? null : null;
  const passed = !!result?.ok;

  const answer = (
    <details
      className="ex-examples"
      onToggle={(e) => {
        if (e.currentTarget.open && !latest.current.sawAnswer) save({ ...latest.current, sawAnswer: true });
      }}
    >
      <summary>Show one good answer</summary>
      <p className="build-meta">Reading it is fine. Then close it and write your own.</p>
      <CodeBlock code={step.answer.trim()} lang="python" />
    </details>
  );

  const left = (
    <>
      <h2>{step.title}</h2>
      <p className="build-goal">{step.goal}</p>
      <Tasks.Provider value={shared}>
        <LessonText text={step.text} lesson={lesson} scenes={scenes} />
      </Tasks.Provider>
      {step.words.length > 0 && <Words words={step.words} />}
      {solo && (
        <label className="build-field">
          <strong>Say the idea first</strong>
          <span>{step.plan}</span>
          <textarea className="chapter-textarea" maxLength={2000} value={data.text ?? ""} onChange={(e) => save({ ...latest.current, text: e.target.value })} />
        </label>
      )}
      {(!solo || startedAt || done) && answer}
      {step.kit && (
        <details className="ex-examples">
          <summary>The code that is already there</summary>
          <CodeBlock code={step.kit.trim()} lang="python" />
        </details>
      )}
    </>
  );

  const right =
    solo && !startedAt && !done ? (
      <section className="build-card il-ready">
        <Timer size={22} aria-hidden />
        <h3>{step.minutes} minutes, no help</h3>
        <p className="build-p">Read the problem and say your idea. Then start the clock and write it from an empty function. If the time runs out, keep going: the clock is only for you.</p>
        <button
          className="btn-primary"
          onClick={() => {
            save({ ...latest.current, startedAt: Date.now() });
            setView("work");
          }}
        >
          Start the clock
        </button>
      </section>
    ) : (
      <>
        <div className="ex-toolbar">
          <span className="ex-toolbar-label">
            Your code <span className="ex-tag">Python</span>
            {done && (
              <span className="ex-badge">
                <CircleCheck size={13} aria-hidden /> Done
              </span>
            )}
            {solo && !done && (
              <span className="il-clock" data-over={elapsed > (step.minutes ?? 0) * 60}>
                <Timer size={13} aria-hidden /> {clockText(elapsed)} of {step.minutes}:00
              </span>
            )}
          </span>
          <button className="btn-secondary ex-btn" onClick={restart}>
            <RotateCcw size={14} aria-hidden /> {own ? "My code from the last step" : "Starting code"}
          </button>
        </div>
        <CodeEditor value={code} onChange={change} onRun={check} onSubmit={check} errorLine={errorLine} label={`Your code for ${step.title}`} />
        <div className="build-run">
          <button className="btn-primary ex-btn" onClick={check} disabled={checking}>
            {checking ? <LoaderCircle size={14} className="ex-spin" aria-hidden /> : <Play size={14} aria-hidden />} Check my code
          </button>
          <span className="ex-keys">
            {outcome && judged !== code ? "The code changed. Check it again." : solo ? "Check as often as you like." : passed ? "Every part works." : "Check after each part. You'll see your own code run."}
          </span>
        </div>
        {loading && <LoadingPython />}
        {missing.length > 0 && (
          <div className="ex-result is-fail build-missing" role="status">
            <div className="ex-result-head">
              <CircleX size={16} aria-hidden /> Your code has no {missing.join(" or ")}
            </div>
            <p className="ex-result-note">
              The checks run your own code, so they need that exact name. The code in the lesson's pictures is an example on another problem, only to watch. If you renamed yours, change the name back. If it's gone, start again from the starting code.
            </p>
            <button className="btn-secondary ex-btn" onClick={restart}>
              <RotateCcw size={14} aria-hidden /> Bring it back
            </button>
          </div>
        )}
        {outcome && !missing.length && (solo ? <Results outcome={outcome} mode="submit" stage="base" total={result?.tests.length ?? 0} /> : <TaskResults tasks={step.tasks} state={state} outcome={outcome} />)}
        {!solo && passed && <Findings findings={result!.findings} />}
        {step.watch && result && !missing.length && result.error?.kind !== "syntax" && <OwnReplay watch={step.watch} code={judged} kit={step.kit} recorder={lesson.recorder} />}
        {(passed || (done && !outcome)) && (
          <section className="build-card build-after">
            <h3>{solo && data.tookSeconds != null ? `Solved in ${clockText(data.tookSeconds)}` : "What you just did"}</h3>
            <div className="build-prose">{md(step.after)}</div>
          </section>
        )}
        {solo && done && finale}
        {(passed || done) && nextLabel && <NextButton label={nextLabel} onClick={onNext} />}
      </>
    );

  return <SideBySide label={solo ? "Solve it" : "Your code"} view={view} onView={setView} left={left} right={right} />;
}

function Findings({ findings }: { findings: JudgeFinding[] }) {
  if (!findings.length) return null;
  return (
    <ul className="il-findings">
      {findings.map((f) => (
        <li key={f.message} data-severity={f.severity}>
          {f.severity === "praise" ? <ThumbsUp size={15} aria-hidden /> : <TriangleAlert size={15} aria-hidden />} {f.message}
        </li>
      ))}
    </ul>
  );
}

/** The learner's own code, recorded while it runs. Opens on the first case that goes wrong. */
function OwnReplay({ watch, code, kit, recorder }: { watch: Watch; code: string; kit: string; recorder: string }) {
  const [runs, setRuns] = useState<Array<Recording | null>>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [at, setAt] = useState(0);
  const [jump, setJump] = useState(0);
  const row = watch.picture.kind !== "calls";

  useEffect(() => {
    let live = true;
    void (async () => {
      const out: Array<Recording | null> = [];
      let bad: string | null = null;
      for (const c of watch.cases) {
        const r = await callPython<Recording>({
          prelude: [kit, recorder],
          code,
          function: row ? "record_lines" : "record_calls",
          args: row ? [c.run, watch.rule, watch.picture.kind === "nodes" ? watch.picture : null] : [c.run],
        });
        if (!live) return;
        if (r.kind === "result" && r.result.value) out.push(r.result.value);
        else {
          bad ??= r.kind === "timeout" ? `Stopped after ${r.seconds} seconds.` : r.kind === "failed" ? r.message : r.result.error?.message ?? null;
          out.push(null);
        }
      }
      if (!live) return;
      const off = watch.cases.findIndex((c, i) => out[i]?.error || (row && out[i] && !same((out[i] as LineRecording).value, c.expect)));
      setRuns(out);
      setProblem(bad);
      setAt(Math.max(0, off));
      setJump(0);
    })();
    return () => {
      live = false;
    };
  }, [watch, code, kit, recorder, row]);

  if (problem) return <p className="il-stopped">Your run can't be shown: {problem}</p>;
  const run = runs[at];
  if (!run) return null;
  const c = watch.cases[at];
  const lines = row ? (run as LineRecording) : null;
  const right = lines ? !lines.error && same(lines.value, c.expect) : !run.error;
  const count = lines ? lines.steps.length : (run as CallRecording).events.length;
  const raised = lines ? -1 : (run as CallRecording).events.findIndex((e) => e.kind === "raise");
  const bad = right ? null : lines?.wrong ?? (raised >= 0 ? raised : run.error && count ? count - 1 : null);
  return (
    <section className="il-own">
      <h3>Your code, running</h3>
      {watch.cases.length > 1 && (
        <div className="il-cases" role="group" aria-label="Which run">
          {watch.cases.map((x, i) => (
            <button
              key={x.label}
              aria-pressed={i === at}
              onClick={() => {
                setAt(i);
                setJump(0);
              }}
            >
              {x.label}
            </button>
          ))}
        </div>
      )}
      {(lines || run.error) && (
        <p className="il-verdict" data-ok={right}>
          {right ? <CircleCheck size={15} aria-hidden /> : <CircleX size={15} aria-hidden />}
          <span>
            {run.error ? "It stopped with an error." : `It returned ${text(lines!.value)}${right ? ", which is right." : "."}`}
            {lines && !right && ` Expected ${text(c.expect)}.`}
          </span>
          {bad !== null && jump !== bad && (
            <button className="link-btn" onClick={() => setJump(bad)}>
              Show me where it goes wrong
            </button>
          )}
        </p>
      )}
      <Replay key={at} title={c.label} code={code} picture={watch.picture} recording={run} at={jump} wrongSay={right ? undefined : watch.rule?.say} head={<span className="il-tag" data-mine>Your code</span>} />
    </section>
  );
}

export function SampleAnswer({ text: answer }: { text: string }) {
  return (
    <section className="build-card il-sample">
      <h3>One good answer</h3>
      <div className="build-prose">
        {answer
          .trim()
          .split(/\n\n+/)
          .map((p) => (
            <p key={p}>{renderInline(p.replace(/\n/g, " "))}</p>
          ))}
      </div>
    </section>
  );
}
