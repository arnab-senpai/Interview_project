import React, { useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { motion } from "framer-motion";
import { Check, ExternalLink, X } from "lucide-react";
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
export const PRACTICE_KINDS = new Set<PrepTask["kind"]>(["problem", "design", "mock", "check", "drill"]);

/** Rows slide in, and a finished row slides out while the rest move up (inside an AnimatePresence list). */
const ROW_MOTION = {
  layout: "position" as const,
  initial: { opacity: 0, y: 4 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, x: 16 },
  transition: { duration: 0.18 },
};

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

/** The Log button and its dialog. Opening a dialog keeps the list still, instead of pushing rows down. */
export function LogAttemptButton({ p, tags, onLogged, label = "Log" }: { p: PrepProblem; tags: MistakeTag[]; onLogged: () => void; label?: string }) {
  const [open, setOpen] = useState(false);
  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger className="btn-secondary prep-log-btn">{label}</Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Backdrop className="sc-backdrop" />
        <Dialog.Popup className="sc-dialog">
          <div className="sc-dialog-head">
            <div>
              <Dialog.Title className="sc-dialog-title">Log {p.title}</Dialog.Title>
              <Dialog.Description className="sc-dialog-sub">
                {p.patternTitle ? `${p.patternTitle} · ` : ""}{p.difficulty}. {p.patternTitle ? "" : "Name the pattern to yourself first; it shows after you save. "}Be honest: the re-solve date depends on it.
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
  if (p.lastResult) return `${RESULT_LABEL[p.lastResult]}${p.dueOn ? ` · back ${day(p.dueOn)}` : ""}`;
  return "";
}

export function ProblemRow({ p, tags, onLogged, note }: { p: PrepProblem; tags: MistakeTag[]; onLogged: () => void; note?: string }) {
  const status = problemStatus(p);
  return (
    <motion.li className="prep-problem" {...ROW_MOTION}>
      <div className="prep-problem-line">
        <span className="prep-diff" data-d={p.difficulty}>
          {p.difficulty}
        </span>
        <a href={p.url} target="_blank" rel="noreferrer" className="prep-problem-title">
          {p.title} <ExternalLink size={12} aria-hidden />
        </a>
        <span className="prep-problem-meta">{note ?? p.patternTitle ?? "Name the pattern first"}</span>
        {status && (
          <span className="prep-problem-status" data-due={Boolean(p.due)}>
            {status}
          </span>
        )}
        <NotesSheetButton
          kind="problem"
          sourceId={p.id}
          sourceTitle={p.title}
          emptyHint="What was the trick, and what would you tell yourself before the re-solve?"
        />
        <LogAttemptButton p={p} tags={tags} onLogged={onLogged} />
      </div>
    </motion.li>
  );
}

/** Where a task without a page of its own is done. */
const TASK_LINK: Record<NonNullable<PrepTask["link"]>, { label: string; route: Route }> = {
  practice: { label: "Practice", route: { name: "practice" } },
  stories: { label: "Stories", route: { name: "stories" } },
  notes: { label: "Notes", route: { name: "notes" } },
  "library-dsa": { label: "Problems", route: { name: "library", tab: "dsa" } },
  "library-lld": { label: "LLD library", route: { name: "library", tab: "lld" } },
};

export function TaskRow({ t, onChanged, actions }: { t: PrepTask & { why?: string | null }; onChanged: () => void; actions: TaskActions }) {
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
    else if (PRACTICE_KINDS.has(t.kind)) setAsking(true);
    else void set(true);
  };
  const { onOpenTopic, onOpenGuide, onOpenDesign, onNavigate } = actions;
  return (
    <motion.li className="prep-task" data-done={Boolean(t.done)} {...ROW_MOTION}>
      <div className="prep-task-line">
        <button className="prep-check" onClick={toggle} aria-pressed={Boolean(t.done)} aria-label={t.done ? `Mark ${t.title} not done` : `Mark ${t.title} done`}>
          {t.done && <Check size={13} aria-hidden />}
        </button>
        <span className="prep-task-track" data-track={t.track}>
          {TRACK_LABEL[t.track]} · {KIND_LABEL[t.kind]}
        </span>
        <span className="prep-task-title">{t.title}</span>
        {t.why && <span className="prep-why">{t.why}</span>}
        {t.language === "java" && (
          <span className="prep-lang" title={t.javaReason ?? undefined}>
            Java
          </span>
        )}
        <span className="prep-task-min">{t.minutes} min</span>
        {t.drillUpToWeek ? (
          <button className="btn-primary prep-log-btn" onClick={() => onNavigate({ name: "patternDrill", taskId: t.id })}>
            {t.done ? "Again" : "Start"}
          </button>
        ) : t.mockId ? (
          <button className="btn-primary prep-log-btn" onClick={() => onNavigate({ name: "mock", id: t.mockId! })}>
            {t.done ? "Open" : "Start"}
          </button>
        ) : t.checkId ? (
          <button className="btn-primary prep-log-btn" onClick={() => onNavigate({ name: "check", id: t.checkId! })}>
            {t.done ? "Open" : "Start"}
          </button>
        ) : t.repairId ? (
          <button className="btn-primary prep-log-btn" onClick={() => onNavigate({ name: "repair", id: t.repairId! })}>
            {t.done ? "Open" : "Start"}
          </button>
        ) : t.machineId ? (
          <button className="btn-primary prep-log-btn" onClick={() => onNavigate({ name: "machine", id: t.machineId! })}>
            {t.done ? "Open" : "Start"}
          </button>
        ) : t.designId ? (
          <button className="btn-primary prep-log-btn" onClick={() => onOpenDesign(t.designId!)}>
            {t.done ? "Again" : "Start"}
          </button>
        ) : t.guideId || t.topicId ? (
          <button className="btn-secondary prep-log-btn" onClick={() => (t.guideId ? onOpenGuide(t.guideId) : onOpenTopic(t.topicId!))}>
            {t.guideId ? "Read" : "Open"}
          </button>
        ) : t.link ? (
          <button className="btn-secondary prep-log-btn" onClick={() => onNavigate(TASK_LINK[t.link!].route)}>
            {TASK_LINK[t.link].label}
          </button>
        ) : null}
      </div>
      {t.language === "java" && t.javaReason && <p className="prep-java-why">Why Java: {t.javaReason}</p>}
      {t.done && t.confidence && <p className="prep-java-why">Felt {t.confidence}</p>}
      {asking && (
        <div className="prep-results" role="group" aria-label="How did it go?">
          <span className="prep-ask">How did it go?</span>
          {(["shaky", "ok", "solid"] as PrepConfidence[]).map((c) => (
            <button key={c} className="prep-chip" onClick={() => void set(true, c)}>
              {c === "ok" ? "OK" : c[0].toUpperCase() + c.slice(1)}
            </button>
          ))}
        </div>
      )}
    </motion.li>
  );
}

/** This week's Monday, as a local YYYY-MM-DD: "start this week" moves the plan here. */
/** Today as a local YYYY-MM-DD. */
export function todayIso(): string {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

