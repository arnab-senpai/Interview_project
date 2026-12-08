import React, { useEffect, useState } from "react";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { prepApi, type MistakeJournal, type PrepResult } from "../api/prep";

interface MistakesViewProps {
  onBack: () => void;
  onOpenGuide: (id: string) => void;
}

const RESULT_TEXT: Record<PrepResult, string> = {
  clean: "solved clean",
  hint: "needed a hint",
  solution: "read the solution",
  failed: "not solved",
};

/** Every DSA attempt that went wrong, grouped by the mistake you tagged, plus patterns you mistook in drills. */
export const MistakesView: React.FC<MistakesViewProps> = ({ onBack, onOpenGuide }) => {
  const [j, setJ] = useState<MistakeJournal | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    prepApi.mistakes().then(setJ, (e) => setError((e as Error).message));
  }, []);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!j) return <div className="learn-home"><div className="learn-loading">Loading…</div></div>;

  return (
    <div className="learn-home guide">
      <article className="guide-article journal">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back to the plan
        </button>
        <div className="learn-kicker">DSA · Mistake journal</div>
        <h1 className="guide-title">What went wrong, and when it comes back</h1>
        <p className="guide-summary">
          Every attempt you logged with a hint, the solution, a miss or a mistake tag. Read the biggest group before a
          mock: it is the habit most likely to cost you in the room.
        </p>
        {j.total === 0 && j.drillMisses.length === 0 && (
          <p className="guide-tip">Nothing here yet. When you log an attempt, pick its main mistake and add a one-line note.</p>
        )}
        {j.byPattern.length > 0 && (
          <div className="journal-patterns">
            {j.byPattern.map((p) => (
              <span key={p.pattern} className="prep-chip">
                {p.pattern} · {p.count}
              </span>
            ))}
          </div>
        )}
        {j.groups.map((g) => (
          <section key={g.id} className="journal-group">
            <h2>
              {g.label} <span className="prep-task-min">{g.count}</span>
            </h2>
            <ul>
              {g.entries.map((e, n) => (
                <li key={`${e.problem.id}-${n}`} className="journal-entry">
                  <div className="journal-line">
                    <a href={e.problem.url} target="_blank" rel="noreferrer">
                      {e.problem.title} <ExternalLink size={12} aria-hidden />
                    </a>
                    <span className="prep-task-min">
                      {e.problem.patternTitle} · {e.attemptedOn} · {RESULT_TEXT[e.result]} · {e.minutes} min
                    </span>
                    <span className="journal-due">
                      {e.retired ? "retired" : e.nextDueOn ? `re-solve ${e.nextDueOn}` : ""}
                    </span>
                  </div>
                  {e.note && <p className="journal-note">{e.note}</p>}
                </li>
              ))}
            </ul>
          </section>
        ))}
        {j.drillMisses.length > 0 && (
          <section className="journal-group">
            <h2>
              Patterns you mistook in drills <span className="prep-task-min">{j.drillMisses.length}</span>
            </h2>
            <ul>
              {j.drillMisses.map((m, n) => (
                <li key={`${m.itemId}-${n}`} className="journal-entry">
                  <div className="journal-line">
                    <span>{m.prompt}</span>
                  </div>
                  <p className="journal-note">
                    You picked {m.chose}; it is {m.pattern}. {m.why}{" "}
                    {m.primerId && (
                      <button className="link-btn" onClick={() => onOpenGuide(m.primerId!)}>
                        Read the primer
                      </button>
                    )}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        )}
      </article>
    </div>
  );
};
