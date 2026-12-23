import { createContext, useContext, useState, type ReactNode, type RefObject } from "react";
import { ArrowRight, CircleCheck, CircleX, Lightbulb, LoaderCircle, SquarePen } from "lucide-react";
import type { Task, Word } from "../../api/build";
import { renderInline, renderMarkdown } from "../../utils/markdown";
import CodeBlock from "../CodeBlock";
import { Results } from "../exercise/ExerciseJudge";
import type { JudgeOutcome } from "../exercise/judgeClient";

/** The parts of a lesson beside an editor, shared by the Build course and the interactive interview lessons. */

export const md = (text: string) => renderMarkdown(text, { code: (code, lang, key) => <CodeBlock key={key} code={code} lang={lang} /> });

export type TaskState = "done" | "failed" | "open";

/** What the task cards inside a sprint's lesson need to know. The lesson itself is only rendered once. */
export const Tasks = createContext<{ tasks: Task[]; state: Record<string, TaskState>; onBuild: (() => void) | null }>({ tasks: [], state: {}, onBuild: null });

export function TaskCard({ id }: { id: string }) {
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
export function SideBySide({ label, view, onView, left, right, leftRef }: { label: string; view: Side; onView: (v: Side) => void; left: ReactNode; right: ReactNode; leftRef?: RefObject<HTMLDivElement> }) {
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
      <div className="build-text" ref={leftRef} tabIndex={0} role="region" aria-label="Lesson">
        {left}
      </div>
      <div className="build-work">{right}</div>
    </div>
  );
}
export type Side = "lesson" | "work";

/** One line per task under the editor. Only the first open one explains itself, so there is one thing to fix. */
export function TaskResults({ tasks, state, outcome }: { tasks: Task[]; state: Record<string, TaskState>; outcome: JudgeOutcome }) {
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

export function Words({ words }: { words: Word[] }) {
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

export function LoadingPython() {
  return (
    <div className="ex-loading" role="status">
      <LoaderCircle size={14} className="ex-spin" aria-hidden /> Loading Python for the first time. This takes a few seconds.
    </div>
  );
}

export function Problem({ text }: { text: string }) {
  return (
    <div className="ex-result is-fail" role="alert">
      <div className="ex-result-head">
        <CircleX size={16} aria-hidden /> Your code stopped with an error
      </div>
      <div className="ex-test-msg">{text}</div>
    </div>
  );
}

export function NextButton({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <button className="btn-primary build-next" onClick={onClick}>
      {label} <ArrowRight size={15} aria-hidden />
    </button>
  );
}
