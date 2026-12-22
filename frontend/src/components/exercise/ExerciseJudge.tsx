import { useCallback, useEffect, useRef, useState } from "react";
import {
  CircleCheck,
  CircleX,
  GitBranchPlus,
  Lightbulb,
  LoaderCircle,
  OctagonAlert,
  Play,
  RotateCcw,
  Send,
  Sparkles,
} from "lucide-react";
import { prepApi, type ExerciseStage, type PrepExercise } from "../../api/prep";
import { renderMarkdown, type MarkdownOptions } from "../../utils/markdown";
import CodeEditor from "./CodeEditor";
import { judge, pythonLoaded, RUN_SECONDS, type JudgeOutcome, type JudgeResult } from "./judgeClient";

/**
 * The judge under an exercise: an editor that opens with the starter, Run (the visible examples)
 * and Submit (examples, hidden tests and design checks). Only tests decide a pass; design checks
 * explain, and only contract checks can block. After a pass, the change request unlocks: a new rule
 * to add without editing what already works.
 */

type Stage = "base" | "change";
type Mode = "run" | "submit";
type Stages = { base?: ExerciseStage; change?: ExerciseStage };

const mod = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform) ? "Cmd" : "Ctrl";

function draftKey(guideId: string, key: string, stage: Stage): string {
  return `systemcraft-exercise:${guideId}:${key}:${stage}`;
}

function readDraft(k: string): string | null {
  try {
    return window.localStorage.getItem(k);
  } catch {
    return null;
  }
}

function writeDraft(k: string, v: string | null): void {
  try {
    if (v == null) window.localStorage.removeItem(k);
    else window.localStorage.setItem(k, v);
  } catch {
    /* not remembered in this browser; the server keeps each Submit */
  }
}

export function TestRow({ t }: { t: JudgeResult["tests"][number] }) {
  const tag = t.group === "examples" ? "example" : t.group === "change tests" ? "new rule" : "hidden test";
  return (
    <li className={`ex-test ${t.passed ? "is-pass" : "is-fail"}`}>
      {t.passed ? <CircleCheck size={15} aria-label="passed" /> : <CircleX size={15} aria-label="failed" />}
      <div>
        <span className="ex-test-desc">{t.description}</span> <span className="ex-tag">{tag}</span>
        {!t.passed && t.message && (
          <div className="ex-test-msg">
            {t.message}
            {t.line ? <span className="ex-line"> (your line {t.line})</span> : null}
          </div>
        )}
      </div>
    </li>
  );
}

const SEVERITY = {
  blocking: { icon: OctagonAlert, label: "Must fix" },
  advice: { icon: Lightbulb, label: "Design note" },
  praise: { icon: Sparkles, label: "Nice" },
} as const;

/** Why a run was stopped, from what it had managed by then. */
export function timeoutAdvice(o: Extract<JudgeOutcome, { kind: "timeout" }>): string {
  const passed = o.finished.filter((t) => t.passed).length;
  const where = o.running ? `It was still working on: ${o.running.description}. ` : "";
  return passed > 0
    ? `${passed} test${passed === 1 ? "" : "s"} passed before this one ran out of time. ${where}If that test has a big input, your idea may be right but do too much work: look for a loop inside a loop, or the same thing computed twice. If not, check that every loop ends.`
    : `${where}Check that every loop ends and every recursive call gets smaller. If they do, the code is doing far more work than it needs.`;
}

export function Results({ outcome, mode, stage, total }: { outcome: JudgeOutcome; mode: Mode; stage: Stage; total: number }) {
  if (outcome.kind === "timeout") {
    return (
      <div className="ex-result is-fail" role="status">
        <div className="ex-result-head">
          <CircleX size={16} aria-hidden /> {outcome.finished.some((t) => t.passed) ? "Too slow, or it never ends" : "Your code never finished"}: stopped after {outcome.seconds} seconds
        </div>
        <p className="ex-result-note">{timeoutAdvice(outcome)}</p>
        {outcome.finished.length > 0 && (
          <ul className="ex-tests">
            {outcome.finished.map((t) => (
              <TestRow key={`${t.group}-${t.name}`} t={t} />
            ))}
          </ul>
        )}
      </div>
    );
  }
  if (outcome.kind === "failed") {
    return (
      <div className="ex-result is-fail" role="status">
        <div className="ex-result-head">
          <CircleX size={16} aria-hidden /> Python could not run here
        </div>
        <p className="ex-result-note">{outcome.message}. Reload the page and try again.</p>
      </div>
    );
  }
  const r = outcome.result;
  if (r.error) {
    const title =
      r.error.kind === "syntax"
        ? "Python cannot read your code"
        : r.error.kind === "runtime"
          ? "Your code stopped with an error"
          : "This exercise is broken, not your code";
    return (
      <div className="ex-result is-fail" role="status">
        <div className="ex-result-head">
          <CircleX size={16} aria-hidden /> {title}
        </div>
        <div className="ex-test-msg">
          {r.error.message}
          {r.error.line && (r.error.kind === "syntax" || r.error.kind === "runtime") ? (
            <span className="ex-line"> (line {r.error.line})</span>
          ) : null}
        </div>
        {(r.error.kind === "lesson" || r.error.kind === "tests") && (
          <p className="ex-result-note">Please report it with the flag button on this page.</p>
        )}
        {r.stdout && <Output text={r.stdout} />}
      </div>
    );
  }
  const passed = r.tests.filter((t) => t.passed).length;
  const blocking = r.findings.some((f) => f.severity === "blocking");
  const allTests = passed === r.tests.length;
  let head: string;
  if (mode === "run") {
    head = allTests ? `Examples pass (${passed} of ${r.tests.length})` : `${passed} of ${r.tests.length} examples pass`;
  } else if (r.ok) {
    head = stage === "change" ? `New rule done: all ${total} tests pass` : `Passed: all ${total} tests pass`;
  } else if (allTests && blocking) {
    head = `All ${total} tests pass, but one design check must be fixed`;
  } else {
    head = `${passed} of ${r.tests.length} tests pass`;
  }
  const good = mode === "run" ? allTests : r.ok;
  return (
    <div className={`ex-result ${good ? "is-pass" : "is-fail"}`} role="status">
      <div className="ex-result-head">
        {good ? <CircleCheck size={16} aria-hidden /> : <CircleX size={16} aria-hidden />} {head}
      </div>
      {r.tests.length > 0 && (
        <ul className="ex-tests">
          {r.tests.map((t) => (
            <TestRow key={`${t.group}-${t.name}`} t={t} />
          ))}
        </ul>
      )}
      {r.findings.length > 0 && (
        <ul className="ex-findings">
          {r.findings.map((f, i) => {
            const S = SEVERITY[f.severity];
            return (
              <li key={i} className={`ex-finding is-${f.severity}`}>
                <S.icon size={15} aria-hidden />
                <div>
                  <span className="ex-finding-label">{S.label}</span> {f.message}
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {mode === "run" && <p className="ex-result-note">Submit runs the hidden tests and the design checks too.</p>}
      {r.stdout && <Output text={r.stdout} />}
    </div>
  );
}

export function Output({ text }: { text: string }) {
  return (
    <details className="ex-output">
      <summary>Printed output</summary>
      <pre>{text}</pre>
    </details>
  );
}

export default function ExerciseJudge({
  guideId,
  exercise,
  stages,
  sawAnswer,
  onRecorded,
  code: codeRenderer,
}: {
  guideId: string;
  exercise: PrepExercise;
  stages: Stages;
  sawAnswer: boolean;
  onRecorded: (stages: Stages) => void;
  code: MarkdownOptions["code"];
}) {
  const basePassed = !!stages.base?.everPassed;
  const [stage, setStage] = useState<Stage>(() => (basePassed && stages.change && !stages.change.everPassed ? "change" : "base"));
  const initial = (s: Stage) =>
    readDraft(draftKey(guideId, exercise.key, s)) ??
    stages[s]?.latest?.code ??
    (s === "change" ? stages.base?.passedCode ?? exercise.starter : exercise.starter);
  const [code, setCode] = useState<string>(() => initial(stage));
  const edited = useRef(readDraft(draftKey(guideId, exercise.key, stage)) != null);
  const [busy, setBusy] = useState<Mode | null>(null);
  const [loading, setLoading] = useState(false);
  const [last, setLast] = useState<{ outcome: JudgeOutcome; mode: Mode; stage: Stage; total: number } | null>(null);
  const [saveNote, setSaveNote] = useState("");
  const [confirmReset, setConfirmReset] = useState(false);

  // Attempts arrive after the editor opens: show the last Submit if nothing was typed here yet.
  useEffect(() => {
    if (!edited.current) setCode(initial(stage));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stages.base?.latest?.code, stages.change?.latest?.code]);

  const onChange = useCallback(
    (v: string) => {
      edited.current = true;
      setCode(v);
      writeDraft(draftKey(guideId, exercise.key, stage), v);
    },
    [guideId, exercise.key, stage],
  );

  const run = useCallback(
    async (mode: Mode) => {
      if (busy) return;
      setBusy(mode);
      setSaveNote("");
      if (!pythonLoaded()) setLoading(true);
      const isChange = stage === "change";
      const outcome = await judge(
        {
          prelude: exercise.prelude,
          code,
          examples: exercise.examples,
          tests: mode === "submit" ? exercise.tests : "",
          checks: mode === "submit" ? exercise.checks : [],
          change_tests: mode === "submit" && isChange ? exercise.changeTests : "",
          base_code: mode === "submit" && isChange ? stages.base?.passedCode ?? null : null,
        },
        () => setLoading(false),
      );
      setLoading(false);
      const total = outcome.kind === "result" ? outcome.result.tests.length : 0;
      setLast({ outcome, mode, stage, total });
      setBusy(null);
      if (mode !== "submit") return;
      const r = outcome.kind === "result" ? outcome.result : null;
      try {
        const saved = await prepApi.logExerciseAttempt(guideId, exercise.key, {
          stage,
          code,
          passed: !!r?.ok,
          testsPassed: r ? r.tests.filter((t) => t.passed).length : 0,
          testsTotal: r ? r.tests.length : 0,
          findings: r ? r.findings.slice(0, 30) : [],
          sawAnswer,
        });
        onRecorded(saved.attempts);
      } catch {
        setSaveNote("This Submit was not saved (offline?). Your code is still in this browser.");
      }
    },
    [busy, stage, code, exercise, stages.base?.passedCode, guideId, sawAnswer, onRecorded],
  );

  const reset = () => {
    if (!confirmReset) {
      setConfirmReset(true);
      window.setTimeout(() => setConfirmReset(false), 4000);
      return;
    }
    setConfirmReset(false);
    const fresh = stage === "change" ? stages.base?.passedCode ?? exercise.starter : exercise.starter;
    writeDraft(draftKey(guideId, exercise.key, stage), null);
    edited.current = false;
    setCode(fresh);
    setLast(null);
  };

  const openChange = () => {
    setStage("change");
    const saved = readDraft(draftKey(guideId, exercise.key, "change"));
    edited.current = saved != null;
    setCode(saved ?? stages.change?.latest?.code ?? stages.base?.passedCode ?? code);
    setLast(null);
  };

  const result = last?.outcome.kind === "result" ? last.outcome.result : null;
  const errLine =
    result?.error && (result.error.kind === "syntax" || result.error.kind === "runtime")
      ? result.error.line
      : result?.tests.find((t) => !t.passed && t.line)?.line ?? null;

  const status = stage === "change" ? stages.change : stages.base;
  return (
    <div className="ex-judge">
      {stage === "change" && (
        <div className="ex-change">
          <div className="ex-change-head">
            <GitBranchPlus size={15} aria-hidden /> Change request
          </div>
          {renderMarkdown(exercise.change, { code: codeRenderer })}
          <p className="ex-result-note">Add to your passing code. The judge notices if you had to edit a class that already worked.</p>
        </div>
      )}
      <div className="ex-toolbar">
        <span className="ex-toolbar-label">
          Your code <span className="ex-tag">Python</span>
          {status?.everPassed && (
            <span className="ex-badge">
              <CircleCheck size={13} aria-hidden /> {status.passedWithAnswer ? "Passed after the answer" : "Passed"}
            </span>
          )}
        </span>
        <span className="ex-toolbar-actions">
          <button className="btn-secondary ex-btn" onClick={reset} disabled={!!busy}>
            <RotateCcw size={14} aria-hidden /> {confirmReset ? "Reset? Click again" : "Reset"}
          </button>
          <button className="btn-secondary ex-btn" onClick={() => run("run")} disabled={!!busy} title={`${mod}+Enter`}>
            {busy === "run" ? <LoaderCircle size={14} className="ex-spin" aria-hidden /> : <Play size={14} aria-hidden />} Run examples
          </button>
          <button className="btn-primary ex-btn" onClick={() => run("submit")} disabled={!!busy} title={`${mod}+Shift+Enter`}>
            {busy === "submit" ? <LoaderCircle size={14} className="ex-spin" aria-hidden /> : <Send size={14} aria-hidden />} Submit
          </button>
        </span>
      </div>
      <CodeEditor
        value={code}
        onChange={onChange}
        onRun={() => run("run")}
        onSubmit={() => run("submit")}
        errorLine={errLine}
        label={`Your code for ${exercise.title}`}
      />
      <div className="ex-keys">
        {mod}+Enter runs the examples, {mod}+Shift+Enter submits. Your code runs in this browser and stops after {RUN_SECONDS} seconds.
      </div>
      {loading && (
        <div className="ex-loading" role="status">
          <LoaderCircle size={14} className="ex-spin" aria-hidden /> Loading Python for the first time. This takes a few seconds.
        </div>
      )}
      {last && <Results outcome={last.outcome} mode={last.mode} stage={last.stage} total={last.total} />}
      {saveNote && <p className="ex-result-note">{saveNote}</p>}
      {exercise.examples.trim() && (
        <details className="ex-examples">
          <summary>The examples Run checks</summary>
          {codeRenderer ? codeRenderer(exercise.examples, "python", "ex-examples") : <pre>{exercise.examples}</pre>}
        </details>
      )}
      {stage === "base" && basePassed && exercise.change && (
        <div className="ex-unlock">
          <span>
            <GitBranchPlus size={15} aria-hidden /> A change request is open: a new rule for the code you just wrote.
          </span>
          <button className="btn-secondary ex-btn" onClick={openChange}>
            Take the change request
          </button>
        </div>
      )}
      {stage === "change" && (
        <button
          className="link-btn ex-back"
          onClick={() => {
            setStage("base");
            setCode(initial("base"));
            setLast(null);
          }}
        >
          Back to the first version
        </button>
      )}
    </div>
  );
}
