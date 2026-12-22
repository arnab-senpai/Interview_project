import { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import type { AnswerPart, WriteupPartId, WrittenAnswer } from "../api/prep";

const CodeEditor = lazy(() => import("./exercise/CodeEditor"));

export type SaveState = "idle" | "saving" | "saved" | "error";

/** Save a value a moment after it stops changing, and at once when the page closes or the learner moves on. */
export function useAutosave<T>(save: (v: T) => Promise<unknown>, delay = 900): { state: SaveState; push: (v: T) => void; flush: () => Promise<void> } {
  const [state, setState] = useState<SaveState>("idle");
  const waiting = useRef<{ v: T } | null>(null);
  const running = useRef<Promise<void>>(Promise.resolve());
  const timer = useRef(0);
  const saveRef = useRef(save);
  saveRef.current = save;

  const flush = useCallback(() => {
    window.clearTimeout(timer.current);
    // One save at a time, so an older answer can never land on top of a newer one.
    running.current = running.current.then(async () => {
      const next = waiting.current;
      if (!next) return;
      waiting.current = null;
      setState("saving");
      try {
        await saveRef.current(next.v);
        setState(waiting.current ? "saving" : "saved");
      } catch {
        waiting.current ??= next;
        setState("error");
        timer.current = window.setTimeout(() => void flush(), 5000);
      }
    });
    return running.current;
  }, []);
  const push = useCallback(
    (v: T) => {
      waiting.current = { v };
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => void flush(), delay);
    },
    [delay, flush],
  );
  useEffect(() => {
    const onHide = () => document.visibilityState === "hidden" && void flush();
    document.addEventListener("visibilitychange", onHide);
    return () => {
      document.removeEventListener("visibilitychange", onHide);
      void flush();
      window.clearTimeout(timer.current);
    };
  }, [flush]);
  return { state, push, flush };
}

export function SaveNote({ state }: { state: SaveState }) {
  const text = { idle: "Saved as you type", saving: "Saving…", saved: "Saved", error: "Not saved yet. Trying again in a few seconds." }[state];
  return (
    <span className="answer-save" data-state={state} role="status">
      {text}
    </span>
  );
}

/** The six parts of a design answer, each with its own box. A hint stays shut until it is asked for. */
export function PartsPad({ parts, value, onChange, now, idPrefix = "part" }: {
  parts: AnswerPart[];
  value: Partial<Record<WriteupPartId, string>>;
  onChange: (id: WriteupPartId, text: string) => void;
  /** The part the clock says you should be on. */
  now?: WriteupPartId;
  idPrefix?: string;
}) {
  return (
    <>
      {parts.map((p) => (
        <section key={p.id} className="writeup-part" data-now={p.id === now}>
          <label htmlFor={`${idPrefix}-${p.id}`} className="writeup-part-head">
            <span className="writeup-part-title">{p.title}</span>
            <span className="writeup-min">{p.minutes} min</span>
          </label>
          <p className="writeup-ask">{p.ask}</p>
          {p.hint && (
            <details className="writeup-hint">
              <summary>Show a hint</summary>
              <p>{p.hint}</p>
            </details>
          )}
          <textarea
            id={`${idPrefix}-${p.id}`}
            className="writeup-text"
            value={value[p.id] ?? ""}
            onChange={(e) => onChange(p.id, e.target.value)}
            rows={p.minutes >= 10 ? 12 : 7}
            spellCheck
          />
        </section>
      ))}
    </>
  );
}

/** Where an answer is written: a code box, plain notes, or the six parts of a design. */
export function AnswerPad({ prose = false, parts, value, onChange, label, id }: {
  prose?: boolean;
  parts: AnswerPart[] | null;
  value: WrittenAnswer;
  onChange: (v: WrittenAnswer) => void;
  label: string;
  id: string;
}) {
  if (parts)
    return <PartsPad idPrefix={id} parts={parts} value={value.parts ?? {}} onChange={(p, text) => onChange({ ...value, parts: { ...value.parts, [p]: text } })} />;
  if (prose)
    return <textarea id={id} className="writeup-text" rows={12} aria-label={label} value={value.text ?? ""} onChange={(e) => onChange({ ...value, text: e.target.value })} spellCheck />;
  return (
    <div className="answer-code">
      <Suspense fallback={<div className="learn-loading">Opening the editor…</div>}>
        <CodeEditor value={value.text ?? ""} onChange={(text) => onChange({ ...value, text })} label={label} />
      </Suspense>
    </div>
  );
}

/** An answer to read, not to change. */
export function AnswerRead({ answer, parts, prose = false }: { answer: WrittenAnswer | null; parts: AnswerPart[] | null; prose?: boolean }) {
  const written = parts ? parts.filter((p) => answer?.parts?.[p.id]?.trim()) : [];
  if (parts ? !written.length : !answer?.text?.trim()) return <p className="writeup-empty">Nothing written.</p>;
  if (!parts) return <pre className={`writeup-yours-text${prose ? "" : " answer-read-code"}`}>{answer!.text}</pre>;
  return (
    <>
      {written.map((p) => (
        <div key={p.id}>
          <div className="writeup-col-head">{p.title}</div>
          <pre className="writeup-yours-text">{answer!.parts![p.id]}</pre>
        </div>
      ))}
    </>
  );
}
