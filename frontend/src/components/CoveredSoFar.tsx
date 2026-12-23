import React from "react";
import type { PrepRhythm, Readiness } from "../api/prep";

/** How much of the plan is done, as plain counts, and the study days of this week. */
export const CoveredSoFar: React.FC<{ readiness: Readiness; rhythm?: PrepRhythm; line?: string | null; children?: React.ReactNode }> = ({ readiness: r, rhythm, line, children }) => {
  const rows: Array<[string, number, number]> = [
    ["DSA problems", r.dsa.done, r.dsa.total],
    ["Low-level design", r.lld.done, r.lld.total],
    ["System design", r.hld.done, r.hld.total],
  ];
  return (
    <section aria-labelledby="covered-title">
      <h2 id="covered-title">Covered so far</h2>
      <dl className="covered">
        {rows.map(([name, done, total]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>
              {done} of {total}
            </dd>
          </div>
        ))}
        {rhythm && (
          <div>
            <dt>Study days this week</dt>
            <dd>{rhythm.metThisWeek ? `${rhythm.thisWeek}, goal met` : `${rhythm.thisWeek} of ${rhythm.goal}`}</dd>
          </div>
        )}
      </dl>
      {line && <p className="day-note">{line}</p>}
      {children}
    </section>
  );
};
