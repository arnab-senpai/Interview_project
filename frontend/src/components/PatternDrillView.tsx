import React, { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Check, ExternalLink, X } from "lucide-react";
import { prepApi, type DrillAnswer, type DrillSession, type DrillStats } from "../api/prep";

interface PatternDrillViewProps {
  taskId?: string;
  onBack: () => void;
  onOpenGuide: (id: string) => void;
}

const SOFT_LIMIT_S = 30;

/** Read a problem's shape and name the pattern before any code: ten questions, about 30 seconds each. */
export const PatternDrillView: React.FC<PatternDrillViewProps> = ({ taskId, onBack, onOpenGuide }) => {
  const [session, setSession] = useState<DrillSession | null>(null);
  const [i, setI] = useState(0);
  const [answer, setAnswer] = useState<DrillAnswer | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  const [results, setResults] = useState<DrillAnswer[]>([]);
  const [stats, setStats] = useState<DrillStats | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const shownAt = useRef(Date.now());

  const begin = useCallback(async () => {
    try {
      setSession(await prepApi.startDrill(taskId ? { taskId } : {}));
      setI(0);
      setAnswer(null);
      setChosen(null);
      setResults([]);
      setStats(null);
      shownAt.current = Date.now();
    } catch (e) {
      setError((e as Error).message);
    }
  }, [taskId]);

  useEffect(() => {
    void begin();
  }, [begin]);

  useEffect(() => {
    if (answer) return;
    const t = window.setInterval(() => setTick((x) => x + 1), 1000);
    return () => window.clearInterval(t);
  }, [answer, i]);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!session) return <div className="learn-home"><div className="learn-loading">Loading…</div></div>;

  const item = session.items[i];
  const summary = results.length === session.items.length ? results[results.length - 1].summary : undefined;
  const elapsed = Math.floor((Date.now() - shownAt.current) / 1000);
  void tick;

  const pick = async (optionId: string) => {
    if (answer) return;
    setChosen(optionId);
    try {
      const a = await prepApi.answerDrill(session.id, item.itemId, optionId, Date.now() - shownAt.current);
      setAnswer(a);
      setResults([...results, a]);
      if (a.summary) setStats(await prepApi.drillStats());
    } catch (e) {
      setError((e as Error).message);
    }
  };
  const next = () => {
    setI(i + 1);
    setAnswer(null);
    setChosen(null);
    shownAt.current = Date.now();
  };

  return (
    <div className="learn-home guide">
      <article className="guide-article drill">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <div className="learn-kicker">
          DSA · Recognition drill
          <span className="prep-dates">{session.patterns ? `The ${session.patterns} patterns your plan has reached` : `Patterns from weeks 1 to ${session.upToWeek}`}</span>
        </div>
        <h1 className="guide-title">Name the pattern</h1>
        {!summary && (
          <>
            <p className="guide-summary">
              Read the problem and pick the pattern you would reach for first, before you think about code. Aim for under{" "}
              {SOFT_LIMIT_S} seconds.
            </p>
            <div className="drill-progress" aria-label={`Question ${i + 1} of ${session.items.length}`}>
              {session.items.map((x, n) => (
                <span key={x.itemId} data-state={n < results.length ? (results[n].correct ? "right" : "wrong") : n === i ? "now" : "todo"} />
              ))}
            </div>
            <section className="drill-card">
              <div className="drill-meta">
                <span>Question {i + 1} of {session.items.length}</span>
                {!answer && <span data-over={elapsed > SOFT_LIMIT_S}>{elapsed}s</span>}
              </div>
              <p className="drill-prompt">{item.prompt}</p>
              <div className="drill-options">
                {item.options.map((o) => {
                  const state = !answer ? undefined : o.id === answer.pattern ? "right" : o.id === chosen ? "wrong" : "dim";
                  return (
                    <button key={o.id} className="drill-option" data-state={state} disabled={Boolean(answer)} onClick={() => void pick(o.id)}>
                      {state === "right" && <Check size={14} aria-hidden />}
                      {state === "wrong" && <X size={14} aria-hidden />}
                      {o.title}
                    </button>
                  );
                })}
              </div>
              {answer && (
                <div className="drill-feedback" data-correct={answer.correct}>
                  <strong>{answer.correct ? "Right." : `It is ${answer.patternTitle}.`}</strong> {answer.why}
                  <div className="drill-links">
                    {answer.primerId && (
                      <button className="link-btn" onClick={() => onOpenGuide(answer.primerId!)}>
                        Read the lesson
                      </button>
                    )}
                    {answer.problem && (
                      <a href={answer.problem.url} target="_blank" rel="noreferrer">
                        {answer.problem.title} on LeetCode <ExternalLink size={12} aria-hidden />
                      </a>
                    )}
                  </div>
                  <button className="btn-primary" onClick={next} autoFocus>
                    Next question
                  </button>
                </div>
              )}
            </section>
          </>
        )}
        {summary && (
          <section className="drill-card">
            <div className="writeup-score">
              {summary.right}/{summary.total}
            </div>
            <p className="guide-summary">
              {summary.seconds} seconds in all, about {Math.round(summary.seconds / summary.total)} a question. Counts as {summary.confidence}
              {session.taskId ? " on this week's drill task" : ""}. Missed questions come back first next time.
            </p>
            {results.some((r) => !r.correct) && (
              <>
                <h2>To look at again</h2>
                <ul className="drill-missed">
                  {results.filter((r) => !r.correct).map((r) => (
                    <li key={r.itemId}>
                      <span>{session.items.find((x) => x.itemId === r.itemId)?.prompt}</span>
                      <span className="prep-task-min">{r.patternTitle}: {r.why}</span>
                    </li>
                  ))}
                </ul>
              </>
            )}
            {stats && (
              <>
                <h2>Accuracy by pattern, all drills</h2>
                <table className="drill-stats">
                  <tbody>
                    {stats.patterns.filter((p) => p.answered > 0).map((p) => (
                      <tr key={p.patternId}>
                        <td>{p.title}</td>
                        <td>{p.right}/{p.answered}</td>
                        <td>{p.avgSeconds}s avg</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )}
            <div className="mock-save">
              <button className="btn-primary" onClick={() => void begin()}>Another drill</button>
              <button className="link-btn" onClick={onBack}>Back</button>
            </div>
          </section>
        )}
      </article>
    </div>
  );
};
