import React, { useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { motion } from "framer-motion";
import { ArrowLeft, Check, X } from "lucide-react";
import { toast } from "sonner";
import type { Route } from "../router";
import { NotesSheetButton } from "./notes/NotesSheetButton";
import { prepApi, type MistakeTag, type PrepConfidence, type PrepProblem, type PrepResult, type PrepTask } from "../api/prep";

/** Shared pieces of the 12-week plan: problem rows with the attempt dialog, task rows, labels. */

export const RESULT_LABEL: Record<PrepResult, string> = {
  clean: "Solved clean",
  hint: "With a hint",
  solution: "Read the solution",
  failed: "Couldn't solve",
};
export const TRACK_LABEL = { dsa: "DSA", lld: "LLD", hld: "HLD", practice: "Practice" } as const;
export const KIND_LABEL: Record<PrepTask["kind"], string> = {
  study: "Study",
  problem: "Problem",
  design: "Design",
  mock: "Mock",
  check: "Check",
  drill: "Drill",
};
/** What a task is, in words: "Low-level design lesson", "Timed system design". */
export function taskKind(t: PrepTask): string {
  const subject = t.track === "lld" ? "Low-level design" : t.track === "hld" ? "System design" : "";
  if (t.kind === "design") return subject ? `Timed ${subject.toLowerCase()}` : "Timed design";
  const word = { study: t.guideId || t.topicId ? "lesson" : "reading", problem: "problem", mock: "mock interview", check: "timed check", drill: "drill" }[t.kind];
  return subject ? `${subject} ${word}` : word[0].toUpperCase() + word.slice(1);
}

export const PRACTICE_KINDS = new Set<PrepTask["kind"]>(["problem", "design", "mock", "check", "drill"]);

/** Rows slide in, and a finished row slides out while the rest move up (inside an AnimatePresence list). */
const ROW_MOTION = {
  layout: "position" as const,
  initial: { opacity: 0, y: 4 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, x: 16 },
  transition: { duration: 0.18 },
};

/** "Tuesday, 22 December", or without the weekday "22 December". */
export function longDay(iso: string, weekday = true): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { ...(weekday ? { weekday: "long" } : {}), day: "numeric", month: "long" });
}

export function weekdayName(iso: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { weekday: "long" });
}

/** For a title in the middle of a sentence: "Two pointers" becomes "two pointers", "LRU cache" stays. */
export function lowerFirst(s: string): string {
  return /^([A-Z]{2}|(Python|Java|Splitwise|Tiffin|Thali)\b)/.test(s) ? s : s.slice(0, 1).toLowerCase() + s.slice(1);
}

export function day(iso: string | null | undefined): string {
  if (!iso) return "";
  return new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
}

/** Where a task's action button goes. */
export interface TaskActions {
  onOpenTopic: (id: string) => void;
  onOpenGuide: (id: string) => void;
  onOpenDesign: (id: string) => void;
  onNavigate: (r: Route) => void;
}

function AttemptForm({ problem, tags, onSaved }: { problem: PrepProblem; tags: MistakeTag[]; onSaved: () => void }) {
  const [minutes, setMinutes] = useState(25);
  const [result, setResult] = useState<PrepResult | null>(null);
  const [mistake, setMistake] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!result) return;
    setBusy(true);
    setError(null);
    try {
      const r = await prepApi.logAttempt(problem.id, { minutes, result, mistake: mistake || null, note: note || null });
      toast.success(problem.title, {
        description: (problem.patternTitle || !r.patternTitle ? "" : `The pattern was ${r.patternTitle}. `) + (r.retired ? "Retired: clean re-solves in a row, after a real gap." : `Logged. Back for a re-solve on ${day(r.nextDueOn)}.`)
          + (r.insightCard ? " Your key insight is now a review card." : ""),
      });
      onSaved();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="prep-attempt" onSubmit={save}>
      <div className="prep-results" role="radiogroup" aria-label="How did it go?">
        {(Object.keys(RESULT_LABEL) as PrepResult[]).map((r) => (
          <button
            key={r}
            type="button"
            role="radio"
            aria-checked={result === r}
            className="prep-chip"
            data-on={result === r}
            data-result={r}
            onClick={() => setResult(r)}
          >
            {RESULT_LABEL[r]}
          </button>
        ))}
      </div>
      <div className="prep-form prep-form-tight">
        <label>
          <span>Minutes</span>
          <input id={`attempt-min-${problem.id}`} type="number" min={1} max={300} value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} />
        </label>
        <label>
          <span>Main mistake</span>
          <select id={`attempt-mistake-${problem.id}`} value={mistake} onChange={(e) => setMistake(e.target.value)}>
            <option value="">None</option>
            {tags.map((t) => (
              <option key={t.id} value={t.id}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        <label className="prep-wide">
          <span>One line to remember (becomes a review card)</span>
          <input
            id={`attempt-note-${problem.id}`}
            type="text"
            maxLength={1000}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="The key idea, e.g. running totals in a dict, because negatives break a window"
          />
        </label>
      </div>
      {error && <p className="prep-error">{error}</p>}
      <div className="sc-dialog-actions">
        <Dialog.Close className="btn-secondary" type="button">
          Cancel
        </Dialog.Close>
        <button className="btn-primary" type="submit" disabled={!result || busy}>
          Save attempt
        </button>
      </div>
    </form>
  );
}

/** The top of a practice page: the way back, its name, and what it takes in one plain sentence. */
export function PageHead({ title, facts, onBack, children }: { title: string; facts?: React.ReactNode; onBack?: () => void; children?: React.ReactNode }) {
  return (
    <header className="task-head">
      {onBack && (
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
      )}
      <h1 className="page-title">{title}</h1>
      {facts && <p className="guide-facts">{facts}</p>}
      {children && <p className="page-sub">{children}</p>}
    </header>
  );
}

/** Tried, and not back for a re-solve yet. */
const solved = (p: PrepProblem) => Boolean(p.lastResult) && !p.due;

/** The button that logs a result, and its dialog. Opening a dialog keeps the list still, instead of pushing rows down.
 * With check, the button is the row's checkbox. */
export function LogAttemptButton({ p, tags, onLogged, label = "Log result", className = "btn-secondary work-btn", check = false }: { p: PrepProblem; tags: MistakeTag[]; onLogged: () => void; label?: string; className?: string; check?: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      {check ? (
        <Dialog.Trigger className="prep-check" data-on={solved(p)} aria-label={solved(p) ? `Log another try at ${p.title}` : `Mark ${p.title} done`}>
          {solved(p) && <Check size={13} aria-hidden />}
        </Dialog.Trigger>
      ) : (
        <Dialog.Trigger className={className}>{label}</Dialog.Trigger>
      )}
      <Dialog.Portal>
        <Dialog.Backdrop className="sc-backdrop" />
        <Dialog.Popup className="sc-dialog">
          <div className="sc-dialog-head">
            <div>
              <Dialog.Title className="sc-dialog-title">Log {p.title}</Dialog.Title>
              <Dialog.Description className="sc-dialog-sub">
                {problemKind(p)}. {p.patternTitle ? "" : "You see it after you save. "}Be honest: the re-solve date depends on it.
              </Dialog.Description>
            </div>
            <Dialog.Close className="icon-btn" aria-label="Close">
              <X size={14} />
            </Dialog.Close>
          </div>
          <AttemptForm
            problem={p}
            tags={tags}
            onSaved={() => {
              setOpen(false);
              onLogged();
            }}
          />
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function problemStatus(p: PrepProblem): string {
  if (p.retired) return "Retired";
  if (p.due) return "Re-solve due";
  if (p.lastResult) return `${RESULT_LABEL[p.lastResult]}${p.dueOn ? `, back ${day(p.dueOn)}` : ""}`;
  return "";
}

/** "Easy, arrays and hashing" */
export function problemKind(p: PrepProblem): string {
  const level = p.difficulty[0].toUpperCase() + p.difficulty.slice(1);
  return `${level}, ${p.patternTitle ? lowerFirst(p.patternTitle) : "name the pattern first"}`;
}

/** One thing to do: a checkbox, its title with a line on what it is, the minutes, and its buttons. */
function WorkRow({ check, title, sub, minutes, done = false, children, below }: { check: React.ReactNode; title: React.ReactNode; sub: React.ReactNode; minutes?: number; done?: boolean; children?: React.ReactNode; below?: React.ReactNode }) {
  return (
    <motion.li className="work-row" data-done={done} {...ROW_MOTION}>
      {check}
      <div className="work-text">
        <div className="work-title">{title}</div>
        <div className="work-sub">{sub}</div>
      </div>
      {minutes ? <span className="work-min">{minutes} min</span> : <span className="work-min" />}
      <div className="work-actions">{children}</div>
      {below && <div className="work-below">{below}</div>}
    </motion.li>
  );
}

export function ProblemRow({ p, tags, onLogged, note, minutes }: { p: PrepProblem; tags: MistakeTag[]; onLogged: () => void; note?: string; minutes?: number }) {
  const status = problemStatus(p);
  return (
    <WorkRow
      check={<LogAttemptButton p={p} tags={tags} onLogged={onLogged} check />}
      title={p.title}
      sub={[problemKind(p), note, status].filter(Boolean).join(". ")}
      minutes={minutes}
      done={solved(p)}
    >
      <NotesSheetButton
        kind="problem"
        sourceId={p.id}
        sourceTitle={p.title}
        emptyHint="What was the trick, and what would you tell yourself before the re-solve?"
      />
      <a className="btn-secondary work-btn" href={p.url} target="_blank" rel="noreferrer" aria-label={`Open ${p.title} on LeetCode in a new tab`}>
        Open
      </a>
      <LogAttemptButton p={p} tags={tags} onLogged={onLogged} />
    </WorkRow>
  );
}

/** Where a task without a page of its own is done. */
const TASK_LINK: Record<NonNullable<PrepTask["link"]>, { label: string; route: Route }> = {
  practice: { label: "Practice", route: { name: "practice" } },
  stories: { label: "Stories", route: { name: "stories" } },
  notes: { label: "Notes", route: { name: "notes" } },
  "library-dsa": { label: "Problems", route: { name: "library", tab: "dsa" } },
  "library-lld": { label: "Lessons", route: { name: "library", tab: "lld" } },
};

/** Where a task is done, and what its button says: null for one with no page (it is only ticked off). */
export function taskAction(t: PrepTask, { onOpenTopic, onOpenGuide, onOpenDesign, onNavigate }: TaskActions): { label: string; go: () => void } | null {
  const start = t.done ? "Open" : "Start";
  if (t.drillUpToWeek) return { label: t.done ? "Again" : "Start", go: () => onNavigate({ name: "patternDrill", taskId: t.id }) };
  if (t.mockId) return { label: start, go: () => onNavigate({ name: "mock", id: t.mockId! }) };
  if (t.checkId) return { label: start, go: () => onNavigate({ name: "check", id: t.checkId! }) };
  if (t.repairId) return { label: start, go: () => onNavigate({ name: "repair", id: t.repairId! }) };
  if (t.machineId) return { label: start, go: () => onNavigate({ name: "machine", id: t.machineId! }) };
  if (t.designId) return { label: t.done ? "Again" : "Start", go: () => onOpenDesign(t.designId!) };
  if (t.guideId) return { label: "Open", go: () => onOpenGuide(t.guideId!) };
  if (t.topicId) return { label: "Open", go: () => onOpenTopic(t.topicId!) };
  if (t.link) return { label: TASK_LINK[t.link].label, go: () => onNavigate(TASK_LINK[t.link!].route) };
  return null;
}

/** Ticks a task off. Practice asks how it went first; the answer decides how soon it comes back. */
export function useTaskDone(t: PrepTask, onChanged: () => void) {
  const [asking, setAsking] = useState(false);
  const set = async (done: boolean, confidence: PrepConfidence | null = null) => {
    setAsking(false);
    try {
      await prepApi.setTask(t.id, { done, confidence });
      if (done) toast.success(t.title, { description: "Marked done.", action: { label: "Undo", onClick: () => void prepApi.setTask(t.id, { done: false }).then(onChanged) } });
      onChanged();
    } catch (e) {
      toast.error((e as Error).message);
    }
  };
  const toggle = () => {
    if (t.done) void set(false);
    else if (PRACTICE_KINDS.has(t.kind)) setAsking((v) => !v);
    else void set(true);
  };
  const ask = asking && (
    <div className="prep-results" role="group" aria-label="How did it go?">
      <span className="prep-ask">How did it go?</span>
      {(["shaky", "ok", "solid"] as PrepConfidence[]).map((c) => (
        <button key={c} className="prep-chip" onClick={() => void set(true, c)}>
          {c === "ok" ? "OK" : c[0].toUpperCase() + c.slice(1)}
        </button>
      ))}
    </div>
  );
  return { toggle, ask };
}

export function TaskRow({ t, onChanged, actions }: { t: PrepTask & { why?: string | null }; onChanged: () => void; actions: TaskActions }) {
  const { toggle, ask } = useTaskDone(t, onChanged);
  const action = taskAction(t, actions);
  const java = t.language === "java" ? `In Java${t.javaReason ? `: ${t.javaReason}` : ""}` : "";
  return (
    <WorkRow
      check={
        <button className="prep-check" data-on={Boolean(t.done)} onClick={toggle} aria-pressed={Boolean(t.done)} aria-label={t.done ? `Mark ${t.title} not done` : `Mark ${t.title} done`}>
          {t.done && <Check size={13} aria-hidden />}
        </button>
      }
      title={t.title}
      sub={[taskKind(t), t.why, java, t.done && t.confidence ? `Felt ${t.confidence}` : ""].filter(Boolean).join(". ")}
      minutes={t.minutes}
      done={Boolean(t.done)}
      below={ask}
    >
      {action && (
        <button className="btn-secondary work-btn" onClick={action.go}>
          {action.label}
        </button>
      )}
    </WorkRow>
  );
}

/** Today as a local YYYY-MM-DD. */
export function todayIso(): string {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

