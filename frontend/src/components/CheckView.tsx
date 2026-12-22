import React, { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Clock, ExternalLink, Timer } from "lucide-react";
import { prepApi, type CheckItem, type CheckOverview, type CheckRun, type PrepResult, type WrittenAnswer } from "../api/prep";
import { AnswerPad, AnswerRead, SaveNote, useAutosave } from "./AnswerPad";
import { clock } from "./MockParts";
import { RESULT_LABEL, day } from "./PrepParts";

interface CheckViewProps {
  checkId: string;
  onBack: () => void;
  onOpenGuide: (id: string) => void;
  onOpenDesign: (id: string) => void;
}

const WRITTEN_RESULT: Record<CheckItem["kind"], Record<PrepResult, string>> = {
  problem: RESULT_LABEL,
  memory: { clean: "All from memory", hint: "Missed a detail", solution: "Had to look it up", failed: "Couldn't write them" },
  design: { clean: "Something in every part", hint: "Got stuck in places", solution: "Only the first parts", failed: "Didn't know where to start" },
};
const RESULTS: PrepResult[] = ["clean", "hint", "solution", "failed"];

function itemName(i: { title: string | null; kind: CheckItem["kind"]; problem?: CheckItem["problem"]; difficulty?: string | null }, n: number): string {
  return i.title ?? i.problem?.title ?? `Problem ${n + 1}${i.difficulty ? `, ${i.difficulty}` : ""}`;
}

/** A baseline or checkpoint: its questions, one clock over all of them, a place to answer, and an honest result. */
export const CheckView: React.FC<CheckViewProps> = ({ checkId, onBack, onOpenGuide, onOpenDesign }) => {
  const [check, setCheck] = useState<CheckOverview | null>(null);
  const [run, setRun] = useState<CheckRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const c = await prepApi.check(checkId);
      const shown = c.runs.find((r) => !r.finished) ?? c.runs[0];
      setRun(shown ? await prepApi.checkRun(shown.id) : null);
      setCheck(c);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [checkId]);
  useEffect(() => {
    void load();
  }, [load]);

  if (!check) return <div className="learn-home">{error ? <p className="prep-error">{error}</p> : <div className="learn-loading">Loading…</div>}</div>;

  const start = async () => {
    setError(null);
    try {
      setRun(await prepApi.startCheck(checkId));
      document.querySelector(".learn-home")?.scrollTo(0, 0);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="learn-home guide">
      <article className="guide-article mock check">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <div className="learn-kicker">
          {check.assessment ? "Online assessment" : "Timed check"}
          <span className="prep-dates">
            <Clock size={12} aria-hidden /> {check.minutes} min
          </span>
        </div>
        <h1 className="guide-title">{check.title}</h1>
        {!run && (
          <>
            <p className="guide-summary">{check.summary}</p>
            <section className="writeup-rules">
              <h2>How this works</h2>
              <ul>
                <li>One clock of {check.minutes} minutes covers everything. It starts when you press the button and keeps counting past zero.</li>
                {check.items.some((i) => i.kind === "problem") && (
                  <li>Problems are ones you have not logged. Submit on LeetCode, and keep your code here. The pattern's name shows at the end.</li>
                )}
                <li>Your answers are saved as you write. If you leave, the same questions are here when you come back.</li>
              </ul>
              {check.assessment && <p>Work alone and in silence, as on the day. Close other tabs, and don't look anything up beyond the language's own documentation.</p>}
              {check.lastNote && (
                <p className="guide-tip">
                  After your last assessment you wrote: {check.lastNote}
                </p>
              )}
              <ol className="writeup-plan">
                {check.items.map((i, n) => (
                  <li key={i.id}>
                    <span>{itemName(i, n)}</span>
                    <span className="writeup-min">{i.minutes} min</span>
                  </li>
                ))}
              </ol>
              <button className="btn-primary" onClick={() => void start()}>
                <Timer size={15} aria-hidden /> Start the {check.minutes}-minute clock
              </button>
            </section>
          </>
        )}
        {error && <p className="prep-error">{error}</p>}
        {run && !run.finished && <Running key={run.id} run={run} onFinished={(r) => { setRun(r); void prepApi.check(checkId).then(setCheck); document.querySelector(".learn-home")?.scrollTo(0, 0); }} />}
        {run?.finished && <Result run={run} onOpenGuide={onOpenGuide} onOpenDesign={onOpenDesign} />}
        {run?.finished && (
          <section className="writeup-past">
            {check.runs.length > 1 && (
              <>
                <h2>Every run</h2>
                <ul>
                  {check.runs.map((r) => (
                    <li key={r.id}>
                      <button className="link-btn" onClick={() => void prepApi.checkRun(r.id).then(setRun)}>{day(r.startedOn)}</button>
                      <span>{r.finished ? `${clock(r.seconds ?? 0)} used` : "not finished"}</span>
                      <span>{r.confidence ?? ""}</span>
                    </li>
                  ))}
                </ul>
              </>
            )}
            <button className="link-btn" onClick={() => void start()}>Take it again{run.items.some((i) => i.problem) ? " with new problems" : ""}</button>
          </section>
        )}
      </article>
    </div>
  );
};

function Running({ run, onFinished }: { run: CheckRun; onFinished: (r: CheckRun) => void }) {
  const [answers, setAnswers] = useState<Record<string, WrittenAnswer>>(() => Object.fromEntries(run.items.map((i) => [i.id, i.answer ?? { seconds: 0 }])));
  const [open, setOpen] = useState(run.items[0].id);
  const [results, setResults] = useState<Record<string, PrepResult>>({});
  const [now, setNow] = useState(Date.now());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const started = useRef(new Date(run.startedAt).getTime());
  const since = useRef(Date.now());
  const answersRef = useRef(answers);
  const { state, push, flush } = useAutosave((v: Record<string, WrittenAnswer>) => prepApi.saveCheckAnswers(run.id, v));

  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);

  /** Add the time since the last call to the open question. */
  const book = () => {
    const at = Date.now();
    const spent = Math.round((at - since.current) / 1000);
    since.current += spent * 1000;
    const a = answersRef.current[open];
    answersRef.current = { ...answersRef.current, [open]: { ...a, seconds: a.seconds + spent } };
  };
  const change = (v: WrittenAnswer) => {
    book();
    answersRef.current = { ...answersRef.current, [open]: { ...v, seconds: answersRef.current[open].seconds } };
    setAnswers(answersRef.current);
    push(answersRef.current);
  };
  const go = (id: string) => {
    book();
    setAnswers(answersRef.current);
    push(answersRef.current);
    setOpen(id);
  };
  const finish = async () => {
    setBusy(true);
    setError(null);
    book();
    push(answersRef.current);
    await flush();
    try {
      onFinished(await prepApi.finishCheck(run.id, results, Math.min(86400, Math.max(0, Math.round((Date.now() - started.current) / 1000)))));
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  };

  const left = run.minutes * 60 - Math.max(0, Math.floor((now - started.current) / 1000));
  const item = run.items.find((i) => i.id === open)!;
  const rated = run.items.every((i) => results[i.id]);

  return (
    <>
      <div className="writeup-clock" data-over={left < 0} role="timer" aria-live="off">
        <Timer size={16} aria-hidden />
        <span className="writeup-clock-time">{clock(left)}</span>
        <span className="writeup-clock-note">{left >= 0 ? "left" : "over time"}</span>
        <SaveNote state={state} />
      </div>
      {run.items.length > 1 && (
        <div className="check-tabs" role="tablist" aria-label="Questions">
          {run.items.map((i, n) => (
            <button key={i.id} role="tab" aria-selected={i.id === open} className="prep-chip" data-on={i.id === open} onClick={() => go(i.id)}>
              {n + 1}. {itemName(i, n)}
            </button>
          ))}
        </div>
      )}
      <section className="mock-round" role={run.items.length > 1 ? "tabpanel" : undefined}>
        {item.problem ? (
          <>
            <a className="mock-problem" href={item.problem.url} target="_blank" rel="noreferrer">
              {item.problem.title} <span className="prep-task-min">· {item.problem.difficulty} · about {item.minutes} min</span> <ExternalLink size={13} aria-hidden />
            </a>
            <p className="today-note">{run.assessment ? "" : "Say the pattern before you code. "}Submit it on LeetCode, and paste your code here to keep it with this check.</p>
          </>
        ) : (
          <>
            <div className="mock-round-head">
              <h2>{item.title}</h2>
              <span className="writeup-min">about {item.minutes} min</span>
            </div>
            {item.prompt && <p className="mock-prompt">{item.prompt}</p>}
          </>
        )}
        <AnswerPad key={item.id} id={`check-${item.id}`} parts={item.parts} value={answers[item.id]} onChange={change} label={`Your answer to ${item.title ?? item.problem?.title}`} />
      </section>
      <section className="check-finish">
        <h2>When you are done, or the time is up</h2>
        {run.items.map((i, n) => (
          <div key={i.id} className="prep-results" role="radiogroup" aria-label={`How did ${itemName(i, n)} go?`}>
            <span className="prep-ask">{itemName(i, n)}</span>
            {RESULTS.map((r) => (
              <button key={r} type="button" role="radio" aria-checked={results[i.id] === r} className="prep-chip" data-on={results[i.id] === r} data-result={r} onClick={() => setResults({ ...results, [i.id]: r })}>
                {WRITTEN_RESULT[i.kind][r]}
              </button>
            ))}
          </div>
        ))}
        <div className="mock-save">
          <button className="btn-primary" disabled={!rated || busy} onClick={() => void finish()}>
            {busy ? "Saving…" : run.assessment ? "Finish the assessment" : "Finish the check"}
          </button>
          {!rated && <span className="prep-task-min">Say how {run.items.length === 1 ? "it" : "each one"} went to finish</span>}
          {error && <span className="prep-error">{error}</span>}
        </div>
      </section>
    </>
  );
}

function Result({ run, onOpenGuide, onOpenDesign }: { run: CheckRun; onOpenGuide: (id: string) => void; onOpenDesign: (id: string) => void }) {
  const over = (run.seconds ?? 0) - run.minutes * 60;
  return (
    <>
      <p className="guide-tip">
        Taken on {day(run.startedOn)} in {clock(run.seconds ?? 0)}
        {over > 0 ? `, ${clock(over)} over` : ""}. Counts as <strong>{run.confidence}</strong> in your plan. {run.after}
      </p>
      {run.assessment && <TimeReview run={run} />}
      {run.items.map((i, n) => (
        <section key={i.id} className="mock-round">
          <div className="mock-round-head">
            <h2>{itemName(i, n)}</h2>
            <span className="writeup-min">
              {i.answer?.seconds ? `${clock(i.answer.seconds)} of about ${i.minutes} min` : `about ${i.minutes} min`}
            </span>
          </div>
          <p className="mock-look">
            {i.result ? WRITTEN_RESULT[i.kind][i.result] : ""}
            {i.problem?.patternTitle ? `. The pattern was ${i.problem.patternTitle}` : ""}
            {i.problem?.dueOn ? `. Back for a re-solve on ${day(i.problem.dueOn)}` : ""}.
          </p>
          <div className="check-links">
            {i.problem && (
              <a className="mock-problem" href={i.problem.url} target="_blank" rel="noreferrer">
                Open on LeetCode <ExternalLink size={13} aria-hidden />
              </a>
            )}
            {i.problem?.primerId && (
              <button className="link-btn" onClick={() => onOpenGuide(i.problem!.primerId!)}>
                Read the {i.problem.patternTitle} lesson
              </button>
            )}
            {i.designId && (
              <button className="link-btn" onClick={() => onOpenDesign(i.designId!)}>
                Open the timed design
              </button>
            )}
          </div>
          <AnswerRead answer={i.answer} parts={i.parts} />
        </section>
      ))}
    </>
  );
}

/** Where the minutes went, next to where they were meant to go, and one line to carry into the next assessment. */
function TimeReview({ run }: { run: CheckRun }) {
  const [note, setNote] = useState(run.note ?? "");
  const { state, push } = useAutosave((v: string) => prepApi.saveCheckNote(run.id, v));
  const most = Math.max(...run.items.map((i) => Math.max(i.answer?.seconds ?? 0, i.minutes * 60)));
  return (
    <section className="time-review" aria-labelledby="time-review">
      <h2 id="time-review">Where the time went</h2>
      <ul className="time-bars">
        {run.items.map((i, n) => {
          const spent = i.answer?.seconds ?? 0;
          return (
            <li key={i.id}>
              <span>{n + 1}. {itemName(i, n)}</span>
              <span className="time-bar" aria-hidden>
                <span className="time-bar-fill" data-over={spent > i.minutes * 60 * 1.4} style={{ width: `${(spent / most) * 100}%` }} />
                <span className="time-bar-mark" style={{ left: `${((i.minutes * 60) / most) * 100}%` }} />
              </span>
              <span className="time-bar-num">
                {clock(spent)} <small>of about {i.minutes}:00</small>
              </span>
            </li>
          );
        })}
      </ul>
      {run.review?.map((r) => <p key={r}>{r}</p>)}
      <label className="writeup-part-title" htmlFor="next-time">
        One thing to do differently in the next assessment
      </label>
      <textarea
        id="next-time"
        className="writeup-text"
        rows={2}
        maxLength={1000}
        value={note}
        onChange={(e) => {
          setNote(e.target.value);
          push(e.target.value);
        }}
      />
      <SaveNote state={state} />
    </section>
  );
}
