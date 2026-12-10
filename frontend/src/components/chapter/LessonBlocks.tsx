import React, { Suspense, lazy, useEffect, useState } from "react";
import { Lightbulb, MessageCircleQuestion, PencilLine } from "lucide-react";
import { renderInline, renderMarkdown, type LessonBlock, type MarkdownOptions } from "../../utils/markdown";
import { useExercise } from "../exercise/ExerciseContext";

// The editor and the Python runner load only on a page with a judged exercise.
const ExerciseJudge = lazy(() => import("../exercise/ExerciseJudge"));

/**
 * The lesson blocks a beginner guide uses between its prose:
 *  - think: a "think first" prompt with a box to write an answer before reading on (kept in this browser)
 *  - qa: the questions a beginner is shy to ask, each answer folded until opened
 *  - exercise: a task, hints revealed one at a time, and the answer behind a reveal. An exercise with
 *    tests also gets a code editor and a judge (components/exercise); its starter, examples, tests,
 *    checks and change request are parts the backend reads, never shown as text here.
 */

type Code = MarkdownOptions["code"];

function storageKey(guideId: string, n: number): string {
  return `systemcraft-think:${guideId}:${n}`;
}

function ThinkFirst({ block, guideId, code }: { block: LessonBlock; guideId: string; code: Code }) {
  const [text, setText] = useState("");
  useEffect(() => {
    try {
      setText(window.localStorage.getItem(storageKey(guideId, block.n)) ?? "");
    } catch {
      /* nothing saved */
    }
  }, [guideId, block.n]);
  const save = (v: string) => {
    setText(v);
    try {
      window.localStorage.setItem(storageKey(guideId, block.n), v);
    } catch {
      /* not remembered, still usable */
    }
  };
  return (
    <aside className="lesson-block lesson-think" aria-label="Think first">
      <div className="lesson-block-head">
        <Lightbulb size={15} aria-hidden /> Think first
      </div>
      <div className="lesson-block-body">{renderMarkdown(block.body, { code })}</div>
      <textarea
        className="lesson-think-input"
        rows={2}
        placeholder="Write your answer before you read on. It stays in this browser."
        value={text}
        onChange={(e) => save(e.target.value)}
        aria-label="Your answer"
      />
    </aside>
  );
}

/** Splits "? question" lines from the answer lines under them. */
function parseQa(body: string): { q: string; a: string }[] {
  const out: { q: string; a: string }[] = [];
  for (const line of body.split("\n")) {
    if (line.startsWith("? ")) out.push({ q: line.slice(2).trim(), a: "" });
    else if (out.length) out[out.length - 1].a += line + "\n";
  }
  return out;
}

function NoDumbQuestions({ block, code }: { block: LessonBlock; code: Code }) {
  const items = parseQa(block.body);
  return (
    <aside className="lesson-block lesson-qa" aria-label="No dumb questions">
      <div className="lesson-block-head">
        <MessageCircleQuestion size={15} aria-hidden /> {block.title || "No dumb questions"}
      </div>
      {items.map((it) => (
        <details key={it.q} className="lesson-qa-item">
          <summary>{renderInline(it.q)}</summary>
          <div className="lesson-qa-answer">{renderMarkdown(it.a, { code })}</div>
        </details>
      ))}
    </aside>
  );
}

/** The "--- name" lines that open an exercise's parts (backend/app/content/exercises.py). */
const PART = /^--- (starter(?: [a-z]+)?|examples|tests|checks|change(?: tests| answer)?|hint|answer)$/;

/** Splits an exercise into its task, its hints and its answer; the judge's parts are left out. */
function parseExercise(body: string): { task: string; hints: string[]; answer: string } {
  const parts: { kind: string; text: string[] }[] = [{ kind: "task", text: [] }];
  let inFence = false;
  for (const line of body.split("\n")) {
    const t = line.trim();
    if (t.startsWith("```")) inFence = !inFence;
    const m = inFence ? null : PART.exec(t);
    if (m) {
      parts.push({ kind: m[1], text: [] });
      continue;
    }
    parts[parts.length - 1].text.push(line);
  }
  const join = (k: string) => parts.filter((p) => p.kind === k).map((p) => p.text.join("\n"));
  return { task: join("task")[0] ?? "", hints: join("hint"), answer: join("answer").join("\n") };
}

function Exercise({ block, code }: { block: LessonBlock; code: Code }) {
  const { task, hints, answer } = parseExercise(block.body);
  const [shown, setShown] = useState(0);
  const [sawAnswer, setSawAnswer] = useState(false);
  const judged = useExercise(block.title);
  return (
    <aside className="lesson-block lesson-exercise" aria-label={`Exercise: ${block.title}`}>
      <div className="lesson-block-head">
        <PencilLine size={15} aria-hidden /> Your turn{block.title ? `: ${block.title}` : ""}
      </div>
      <div className="lesson-block-body">{renderMarkdown(task, { code })}</div>
      {judged && (
        <Suspense fallback={<div className="ex-loading">Opening the editor...</div>}>
          <ExerciseJudge
            guideId={judged.guideId}
            exercise={judged.exercise}
            stages={judged.stages}
            sawAnswer={sawAnswer}
            onRecorded={(s) => judged.recordAttempts(judged.exercise.key, s)}
            code={code}
          />
        </Suspense>
      )}
      {hints.slice(0, shown).map((h, i) => (
        <div key={i} className="lesson-hint">
          <span className="lesson-hint-label">Hint {i + 1}</span>
          {renderMarkdown(h, { code })}
        </div>
      ))}
      <div className="lesson-actions">
        {shown < hints.length && (
          <button className="btn-secondary" onClick={() => setShown(shown + 1)}>
            Show hint {shown + 1} of {hints.length}
          </button>
        )}
      </div>
      {answer.trim() && (
        <details className="lesson-answer" onToggle={(e) => e.currentTarget.open && setSawAnswer(true)}>
          <summary>Show the answer</summary>
          {renderMarkdown(answer, { code })}
        </details>
      )}
    </aside>
  );
}

export function LessonBlockView({ block, guideId, code }: { block: LessonBlock; guideId: string; code: Code }): React.ReactElement {
  if (block.kind === "think") return <ThinkFirst block={block} guideId={guideId} code={code} />;
  if (block.kind === "qa") return <NoDumbQuestions block={block} code={code} />;
  return <Exercise block={block} code={code} />;
}
