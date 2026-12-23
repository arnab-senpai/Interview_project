import React, { useEffect, useState } from "react";
import { prepApi, type MistakeJournal, type PrepResult } from "../api/prep";
import { PageHead, day, lowerFirst } from "./PrepParts";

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

  if (error) return <div className="learn-home plan-page"><p className="prep-error">{error}</p></div>;
  if (!j) return <div className="learn-home plan-page"><div className="learn-loading">Loading…</div></div>;

  return (
    <div className="learn-home plan-page task-page">
      <article className="guide-article journal">
        <PageHead title="What keeps going wrong" onBack={onBack}>
          Every attempt you logged with a hint, the solution, a miss or a mistake tag. Read the biggest group before a mock, because it is the habit most likely to
          cost you in the room.
        </PageHead>
        {j.total === 0 && j.drillMisses.length === 0 && (
          <p className="day-note">Nothing here yet. When you log an attempt, pick its main mistake and add a one-line note.</p>
        )}
        {j.byPattern.length > 0 && <p className="day-note">Most often in {j.byPattern.map((p) => `${lowerFirst(p.pattern)} (${p.count})`).join(", ")}.</p>}
        {j.groups.map((g) => (
          <section key={g.id} className="lesson-group">
            <h2 className="day-h2">{g.label}</h2>
            <ul className="lesson-rows">
              {g.entries.map((e, n) => (
                <li key={`${e.problem.id}-${n}`} className="journal-entry">
                  <div>
                    <a className="work-title" href={e.problem.url} target="_blank" rel="noreferrer" aria-label={`Open ${e.problem.title} on LeetCode in a new tab`}>
                      {e.problem.title}
                    </a>
                    <div className="work-sub">
                      {e.problem.patternTitle}, {RESULT_TEXT[e.result]} on {day(e.attemptedOn)} in {e.minutes} min
                    </div>
                    {e.note && <p className="journal-note">{e.note}</p>}
                  </div>
                  <span className="lesson-fact">{e.retired ? "Retired" : e.nextDueOn ? `Back on ${day(e.nextDueOn)}` : ""}</span>
                </li>
              ))}
            </ul>
          </section>
        ))}
        {j.drillMisses.length > 0 && (
          <section className="lesson-group">
            <h2 className="day-h2">Patterns you mistook in drills</h2>
            <ul className="lesson-rows">
              {j.drillMisses.map((m, n) => (
                <li key={`${m.itemId}-${n}`} className="journal-entry">
                  <div>
                    <div className="work-title">{m.prompt}</div>
                    <p className="journal-note">
                      You picked {m.chose}. It is {m.pattern}. {m.why}
                    </p>
                  </div>
                  {m.primerId && (
                    <button className="link-btn" onClick={() => onOpenGuide(m.primerId!)}>
                      Read the lesson
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}
      </article>
    </div>
  );
};
