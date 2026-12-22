import { useEffect, useRef, useState } from "react";
import { ExternalLink, Pause, Play, RotateCcw } from "lucide-react";
import type { MockRound, RoundScores } from "../api/prep";

export const LEVELS = [
  { v: 1, label: "Strong no" },
  { v: 2, label: "No" },
  { v: 3, label: "Yes" },
  { v: 4, label: "Strong yes" },
];

export const KIND_LABEL: Record<MockRound["kind"], string> = { dsa: "DSA round", lld: "LLD round", hld: "HLD round", behavioral: "Behavioural round" };

export function levelText(avg: number | null | undefined): string {
  if (avg == null) return "not scored";
  return `${avg.toFixed(2)} of 4`;
}

export function clock(seconds: number): string {
  const s = Math.abs(Math.round(seconds));
  return `${seconds < 0 ? "+" : ""}${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** The round's question, and its LeetCode problem for a DSA round. */
export function RoundBrief({ r }: { r: MockRound }) {
  return (
    <>
      {r.kind === "behavioral" ? (
        <ol className="mock-questions">
          {r.prompt.split(/\s*\d\.\s+/).filter(Boolean).map((q) => (
            <li key={q}>{q}</li>
          ))}
        </ol>
      ) : (
        <p className="mock-prompt">{r.prompt}</p>
      )}
      {r.problem && (
        <a className="mock-problem" href={r.problem.url} target="_blank" rel="noreferrer">
          {r.problem.title} <span className="prep-task-min">· {r.problem.patternTitle ? `${r.problem.patternTitle} · ` : ""}medium</span> <ExternalLink size={13} aria-hidden />
        </a>
      )}
    </>
  );
}

/** A countdown the interviewer or learner starts and pauses. ``used`` is the time already on it, in seconds, and
 * ``onUsed`` hears the new total whenever it stops or a minute passes. */
export function RoundClock({ minutes, used = 0, onUsed }: { minutes: number; used?: number; onUsed?: (seconds: number) => void }) {
  const [spent, setSpent] = useState(used);
  const [running, setRunning] = useState(false);
  const report = useRef(onUsed);
  report.current = onUsed;
  useEffect(() => {
    if (!running) return;
    // From the time of day, not by counting ticks: a browser slows ticks down while LeetCode is in front.
    const from = Date.now() - spent * 1000;
    const total = () => Math.floor((Date.now() - from) / 1000);
    let told = Math.floor(spent / 60);
    const t = window.setInterval(() => {
      setSpent(total());
      if (Math.floor(total() / 60) !== told) {
        told = Math.floor(total() / 60);
        report.current?.(total());
      }
    }, 1000);
    return () => {
      window.clearInterval(t);
      report.current?.(total());
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running]);
  const left = minutes * 60 - spent;
  return (
    <div className="mock-clock" data-over={left < 0}>
      <span className="writeup-clock-time">{clock(left)}</span>
      <button className="btn-secondary" onClick={() => setRunning(!running)}>
        {running ? <Pause size={13} aria-hidden /> : <Play size={13} aria-hidden />} {running ? "Pause" : spent === 0 ? "Start the clock" : "Resume"}
      </button>
      {spent > 0 && !running && (
        <button className="link-btn" onClick={() => { setSpent(0); onUsed?.(0); }}>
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
