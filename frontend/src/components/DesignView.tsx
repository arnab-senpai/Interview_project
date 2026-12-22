import React, { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowLeft, Check, Clock, Timer } from "lucide-react";
import {
  prepApi,
  type PrepDesign,
  type PrepTask,
  type WriteupPartId,
  type Writeup,
  type WriteupSummary,
} from "../api/prep";
import { PartsPad } from "./AnswerPad";
import { FollowUps } from "./FollowUps";
import { clock } from "./MockParts";
import { day } from "./PrepParts";
import { renderMarkdown } from "../utils/markdown";
import { ShelfLinks } from "./ShelfView";

interface DesignViewProps {
  designId: string;
  onBack: () => void;
  /** Opens an Engineer's shelf entry (a guide) that goes with this design. */
  onOpenGuide?: (id: string) => void;
  /** Opens the baseline where this design was answered cold. */
  onOpenCheck?: (id: string) => void;
}

type Loaded = PrepDesign & { task: PrepTask | null; writeups: WriteupSummary[]; baselines: Array<{ id: string; checkId: string; startedOn: string }> };
type Draft = { startedAt: number; answers: Partial<Record<WriteupPartId, string>> };
type Phase = { kind: "intro" } | { kind: "writing"; draft: Draft } | { kind: "review"; writeup: Writeup };

const draftKey = (id: string) => `systemcraft.writeup.${id}`;

function loadDraft(id: string): Draft | null {
  try {
    const raw = localStorage.getItem(draftKey(id));
    return raw ? (JSON.parse(raw) as Draft) : null;
  } catch {
    return null;
  }
}

function toTop() {
  window.scrollTo(0, 0);
  document.querySelector(".learn-home")?.scrollTo(0, 0);
}

const CONFIDENCE_TEXT = { solid: "solid", ok: "ok", shaky: "shaky" } as const;

/** A timed HLD write-up: 45 minutes, six parts, then the reference answer and a 12-point self-graded rubric. */
export const DesignView: React.FC<DesignViewProps> = ({ designId, onBack, onOpenGuide, onOpenCheck }) => {
  const [design, setDesign] = useState<Loaded | null>(null);
  const [phase, setPhase] = useState<Phase>({ kind: "intro" });
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const d = await prepApi.design(designId);
      setDesign(d);
      const draft = loadDraft(designId);
      if (draft) setPhase({ kind: "writing", draft });
    } catch (e) {
      setError((e as Error).message);
    }
  }, [designId]);

  useEffect(() => {
    void load();
  }, [load]);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!design) return <div className="learn-home"><div className="learn-loading">Loading…</div></div>;

  const start = () => {
    const draft: Draft = { startedAt: Date.now(), answers: {} };
    localStorage.setItem(draftKey(designId), JSON.stringify(draft));
    setPhase({ kind: "writing", draft });
    toTop();
  };
  const openPast = async (id: string) => {
    try {
      setPhase({ kind: "review", writeup: await prepApi.writeup(id) });
      toTop();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="learn-home guide">
      <article className="guide-article writeup">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <div className="learn-kicker">
          HLD · Timed design
          <span className="prep-dates">
            <Clock size={12} aria-hidden /> {design.minutes} min · six parts · 12-point rubric
          </span>
        </div>
        <h1 className="guide-title">{design.title}</h1>
        {phase.kind === "intro" && <Intro design={design} onStart={start} onOpenPast={openPast} />}
        {phase.kind === "writing" && (
          <Writing
            design={design}
            draft={phase.draft}
            onSubmitted={(w) => {
              localStorage.removeItem(draftKey(designId));
              setPhase({ kind: "review", writeup: w });
              toTop();
            }}
          />
        )}
        {phase.kind !== "writing" && onOpenCheck && design.baselines.length > 0 && (
          <p className="today-note">
            You answered this cold on {day(design.baselines[0].startedOn)}.{" "}
            <button className="link-btn" onClick={() => onOpenCheck(design.baselines[0].checkId)}>
              Open that answer
            </button>{" "}
            {phase.kind === "intro" ? "after this attempt, to see how far you have come." : "and compare."}
          </p>
        )}
        {phase.kind === "review" && (
          <Review
            design={design}
            writeup={phase.writeup}
            onGraded={(w) => {
              setPhase({ kind: "review", writeup: { ...phase.writeup, ...w } });
              void prepApi.design(designId).then(setDesign);
            }}
            onAgain={() => {
              setPhase({ kind: "intro" });
              toTop();
            }}
          />
        )}
        <footer className="guide-sources">
          <div className="guide-sources-head">Sources · checked {design.lastVerified}</div>
          <ul>
            {design.sources.map((s) => (
              <li key={s.title}>
                {s.url ? (
                  <a href={s.url} target="_blank" rel="noreferrer">
                    {s.title}
                  </a>
                ) : (
                  s.title
                )}
              </li>
            ))}
          </ul>
        </footer>
        {/* Not while the clock runs: the shelf is for before and after the attempt. */}
        {onOpenGuide && phase.kind !== "writing" && (
          <ShelfLinks forRef={designId} onOpen={onOpenGuide} title="Real systems behind this design" />
        )}
      </article>
    </div>
  );
};

function Intro({ design, onStart, onOpenPast }: { design: Loaded; onStart: () => void; onOpenPast: (id: string) => void }) {
  return (
    <>
      <div className="guide-body">{renderMarkdown(design.prompt)}</div>
      <section className="writeup-rules">
        <h2>How this works</h2>
        <ul>
          <li>The clock runs for {design.minutes} minutes once you start. It keeps counting past zero, so you see how far over you went.</li>
          <li>Write in plain text, the way you would talk it through on a whiteboard. Your draft is kept in this browser if you leave.</li>
          <li>No notes and no searching. The reference answer opens only after you submit.</li>
          <li>Then you tick the 12 rubric points you really covered. The score sets how this task counts toward HLD readiness.</li>
        </ul>
        <ol className="writeup-plan">
          {design.parts.map((p) => (
            <li key={p.id}>
              <span>{p.title}</span>
              <span className="writeup-min">{p.minutes} min</span>
            </li>
          ))}
        </ol>
        <button className="btn-primary" onClick={onStart}>
          <Timer size={15} aria-hidden /> Start the {design.minutes}-minute clock
        </button>
      </section>
      {design.writeups.length > 0 && (
        <section className="writeup-past">
          <h2>Your earlier write-ups</h2>
          <ul>
            {design.writeups.map((w) => (
              <li key={w.id}>
                <button className="link-btn" onClick={() => onOpenPast(w.id)}>
                  {w.writtenOn}
                </button>
                <span>{clock(w.seconds)} used</span>
                <span>{w.score === null ? "not graded yet" : `${w.score}/12 · ${CONFIDENCE_TEXT[w.confidence!]}`}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

function Writing({ design, draft, onSubmitted }: { design: Loaded; draft: Draft; onSubmitted: (w: Writeup) => void }) {
  const [answers, setAnswers] = useState(draft.answers);
  const [now, setNow] = useState(Date.now());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);

  const elapsed = Math.max(0, Math.floor((now - draft.startedAt) / 1000));
  const left = design.minutes * 60 - elapsed;

  // Which part the clock says you should be on, from each part's suggested minutes.
  const onPart = useMemo(() => {
    let acc = 0;
    for (const p of design.parts) {
      acc += p.minutes * 60;
      if (elapsed < acc) return p.id;
    }
    return design.parts[design.parts.length - 1].id;
  }, [design.parts, elapsed]);

  const change = (id: WriteupPartId, text: string) => {
    const next = { ...answers, [id]: text };
    setAnswers(next);
    localStorage.setItem(draftKey(design.id), JSON.stringify({ ...draft, answers: next }));
  };

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      onSubmitted(await prepApi.submitWriteup(design.id, answers, elapsed));
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  };

  return (
    <>
      <div className="writeup-clock" data-over={left < 0} role="timer" aria-live="off">
        <Timer size={16} aria-hidden />
        <span className="writeup-clock-time">{left >= 0 ? clock(left) : clock(left)}</span>
        <span className="writeup-clock-note">{left >= 0 ? "left" : "over time"}</span>
        <button className="btn-primary writeup-submit" onClick={() => void submit()} disabled={busy}>
          {busy ? "Submitting…" : (
            <>
              Submit<span className="writeup-submit-long"> and see the reference</span>
            </>
          )}
        </button>
      </div>
      <details className="writeup-prompt">
        <summary>The question</summary>
        <div className="guide-body">{renderMarkdown(design.prompt)}</div>
      </details>
      <PartsPad parts={design.parts} value={answers} onChange={change} now={onPart} />
      {error && <p className="prep-error">{error}</p>}
    </>
  );
}

function Review({ design, writeup, onGraded, onAgain }: {
  design: Loaded;
  writeup: Writeup;
  onGraded: (w: Writeup) => void;
  onAgain: () => void;
}) {
  const [ticks, setTicks] = useState<Set<string>>(new Set(writeup.ticks ?? []));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const parts = writeup.design?.parts ?? design.parts;

  const toggle = (id: string) => {
    const next = new Set(ticks);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setTicks(next);
  };

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      onGraded(await prepApi.gradeWriteup(writeup.id, [...ticks]));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <p className="guide-tip">
        Written on {writeup.writtenOn} in {clock(writeup.seconds)}
        {writeup.seconds > design.minutes * 60 ? ` (${clock(design.minutes * 60 - writeup.seconds)} over)` : ""}. Read each part of
        the reference beside yours, then tick only the points you really covered. Partly covered does not count.
      </p>
      {parts.map((p) => (
        <section key={p.id} className="writeup-review-part">
          <h2 className="writeup-part-title">{p.title}</h2>
          <div className="writeup-compare">
            <div className="writeup-yours">
              <div className="writeup-col-head">Yours</div>
              {writeup.answers[p.id]?.trim() ? (
                <pre className="writeup-yours-text">{writeup.answers[p.id]}</pre>
              ) : (
                <p className="writeup-empty">Nothing written.</p>
              )}
            </div>
            <div className="writeup-ref">
              <div className="writeup-col-head">Reference</div>
              <div className="guide-body">{renderMarkdown(p.reference ?? "")}</div>
            </div>
          </div>
          <div className="writeup-rubric" role="group" aria-label={`${p.title} rubric`}>
            {design.rubric
              .filter((r) => r.part === p.id)
              .map((r) => (
                <label key={r.id} className="writeup-tick" data-on={ticks.has(r.id)}>
                  <input type="checkbox" checked={ticks.has(r.id)} onChange={() => toggle(r.id)} />
                  <span>{r.text}</span>
                </label>
              ))}
          </div>
        </section>
      ))}
      <div className="writeup-grade">
        <span className="writeup-score">{ticks.size}/12</span>
        <button className="btn-primary" onClick={() => void save()} disabled={busy}>
          {busy ? "Saving…" : writeup.score === null ? "Save my score" : "Update my score"}
        </button>
        {writeup.score !== null && writeup.confidence && (
          <span className="writeup-saved">
            <Check size={14} aria-hidden /> Saved {writeup.score}/12, counted as {CONFIDENCE_TEXT[writeup.confidence]}
            {design.task ? ` on "${design.task.title}"` : ""}.
          </span>
        )}
        <button className="link-btn" onClick={onAgain}>
          Write it again
        </button>
      </div>
      {writeup.score !== null && (
        <FollowUps
          items={writeup.design?.followUps ?? []}
          title="Now defend it"
          intro="An interviewer does not stop at your drawing. Answer each question out loud in about two minutes, using your own design, then open the answer."
        />
      )}
      <p className="writeup-scale">10 to 12 counts as solid, 7 to 9 as ok, below 7 as shaky. Come back to a shaky one a week later.</p>
      {error && <p className="prep-error">{error}</p>}
    </>
  );
}
