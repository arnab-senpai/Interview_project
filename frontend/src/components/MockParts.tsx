import { useEffect, useState } from "react";
import { ExternalLink, Pause, Play, RotateCcw } from "lucide-react";
import type { MockRound, RoundScores } from "../api/prep";

export const LEVELS = [
  { v: 1, label: "Strong no" },
  { v: 2, label: "No" },
  { v: 3, label: "Yes" },
  { v: 4, label: "Strong yes" },
];

export const KIND_LABEL: Record<MockRound["kind"], string> = { dsa: "DSA round", lld: "LLD round", hld: "HLD round" };

export function levelText(avg: number | null | undefined): string {
  if (avg == null) return "not scored";
  return `${avg.toFixed(2)} of 4`;
}

/** The round's question, and its LeetCode problem for a DSA round. */
export function RoundBrief({ r }: { r: MockRound }) {
  return (
    <>
      <p className="mock-prompt">{r.prompt}</p>
      {r.problem && (
        <a className="mock-problem" href={r.problem.url} target="_blank" rel="noreferrer">
          {r.problem.title} <span className="prep-task-min">· {r.problem.patternTitle} · medium</span> <ExternalLink size={13} aria-hidden />
        </a>
      )}
    </>
  );
}

/** A countdown the interviewer or learner starts and pauses; nothing is stored. */
export function RoundClock({ minutes }: { minutes: number }) {
  const [left, setLeft] = useState(minutes * 60);
  const [running, setRunning] = useState(false);
  useEffect(() => {
    if (!running) return;
    const t = window.setInterval(() => setLeft((x) => x - 1), 1000);
    return () => window.clearInterval(t);
  }, [running]);
  const s = Math.abs(left);
  return (
    <div className="mock-clock" data-over={left < 0}>
      <span className="writeup-clock-time">
        {left < 0 ? "+" : ""}
        {Math.floor(s / 60)}:{String(s % 60).padStart(2, "0")}
      </span>
      <button className="btn-secondary" onClick={() => setRunning(!running)}>
        {running ? <Pause size={13} aria-hidden /> : <Play size={13} aria-hidden />} {running ? "Pause" : left === minutes * 60 ? "Start the clock" : "Resume"}
      </button>
      {left !== minutes * 60 && (
        <button className="link-btn" onClick={() => { setRunning(false); setLeft(minutes * 60); }}>
          <RotateCcw size={12} aria-hidden /> Reset
        </button>
      )}
    </div>
  );
}

/** Score one round: each rubric dimension from 1 (strong no) to 4 (strong yes), plus a note. */
export function RubricScorer({ r, initial, saveLabel, onSave }: {
  r: MockRound;
  initial: RoundScores | null;
  saveLabel: string;
  onSave: (s: RoundScores) => Promise<void>;
}) {
  const [scores, setScores] = useState<Record<string, number>>(initial?.scores ?? {});
  const [note, setNote] = useState(initial?.note ?? "");
  const [state, setState] = useState<"idle" | "saving" | "saved">(initial ? "saved" : "idle");
  const [error, setError] = useState<string | null>(null);
  const complete = r.rubric.every((d) => scores[d.id]);

  const save = async () => {
    setState("saving");
    setError(null);
    try {
      await onSave({ scores, note: note.trim() || null });
      setState("saved");
    } catch (e) {
      setError((e as Error).message);
      setState("idle");
    }
  };

  return (
    <div className="mock-rubric">
      {r.rubric.map((d) => (
        <fieldset key={d.id} className="mock-dim">
          <legend>{d.label}</legend>
          <p className="mock-look">{d.look}</p>
          <div className="mock-levels" role="radiogroup" aria-label={d.label}>
            {LEVELS.map((l) => (
              <button
                key={l.v}
                type="button"
                role="radio"
                aria-checked={scores[d.id] === l.v}
                className="prep-chip"
                data-on={scores[d.id] === l.v}
                onClick={() => {
                  setScores({ ...scores, [d.id]: l.v });
                  setState("idle");
                }}
              >
                {l.v} · {l.label}
              </button>
            ))}
          </div>
        </fieldset>
      ))}
      <label className="mock-note">
        <span>Notes: what went well, and the one thing to fix first</span>
        <textarea rows={3} value={note} onChange={(e) => { setNote(e.target.value); setState("idle"); }} />
      </label>
      <div className="mock-save">
        <button className="btn-primary" disabled={!complete || state === "saving"} onClick={() => void save()}>
          {state === "saving" ? "Saving…" : saveLabel}
        </button>
        {state === "saved" && <span className="writeup-saved">Saved</span>}
        {!complete && <span className="prep-task-min">Score all {r.rubric.length} to save</span>}
        {error && <span className="prep-error">{error}</span>}
      </div>
    </div>
  );
}
