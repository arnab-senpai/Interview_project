import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AnimatePresence } from "framer-motion";
import type { Route } from "../router";
import { api } from "../api/client";
import { prepApi, type CheckOverview, type MachineOverview, type RepairOverview, type DrillStats, type MockSummary, type PrepDsa } from "../api/prep";
import { ProblemRow, day } from "./PrepParts";

interface PracticeViewProps {
  onNavigate: (r: Route) => void;
  onOpenGuide: (id: string) => void;
}

const RESOLVE_MINUTES = 20;
const CARD_MINUTES = 1.5;

/** Something longer to sit down for: a mock, an assessment, a build. */
interface Item {
  id: string;
  title: string;
  minutes: number;
  planWeek?: number | null;
  /** What happened last time, or null when it was never started. */
  last: string | null;
  route: Route;
}

interface Group {
  title: string;
  note: string;
  items: Item[];
  link?: { label: string; go: () => void };
}

function lastRun(r: { startedOn: string; finished: boolean; confidence?: string | null } | undefined): string | null {
  if (!r) return null;
  return r.finished ? `${r.confidence ? `Went ${r.confidence === "ok" ? "OK" : r.confidence}` : "Finished"} on ${day(r.startedOn)}` : `Started on ${day(r.startedOn)}, not finished`;
}

const times = (n: number) => (n === 1 ? "once" : n === 2 ? "twice" : `${n} times`);
const plural = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;

function PracticeGroup({ group, onNavigate }: { group: Group; onNavigate: (r: Route) => void }) {
  if (group.items.length === 0) return null;
  return (
    <section className="practice-group">
      <h2 className="day-h2">{group.title}</h2>
      <p className="day-note">
        {group.note}
        {group.link && (
          <>
            {" "}
            <button className="link-btn" onClick={group.link.go}>
              {group.link.label}
            </button>
          </>
        )}
      </p>
      <ul className="lesson-rows">
        {group.items.map((i) => (
          <li key={i.id} className="practice-row">
            <div>
              <div className="work-title">{i.title}</div>
              <div className="work-sub">{i.last ?? (i.planWeek ? `${i.minutes} min, in week ${i.planWeek} of your plan` : `${i.minutes} min`)}</div>
            </div>
            <button className="btn-secondary work-btn" aria-label={`${i.last ? "Open" : "Start"} ${i.title}`} onClick={() => onNavigate(i.route)}>
              {i.last ? "Open" : "Start"}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Everything that tests recall, in one place: what is due, quick drills, mocks and the mistakes to fix. */
export const PracticeView: React.FC<PracticeViewProps> = ({ onNavigate, onOpenGuide }) => {
  const [dsa, setDsa] = useState<PrepDsa | null>(null);
  const [reviewDue, setReviewDue] = useState<number | null>(null);
  const [drills, setDrills] = useState<DrillStats | null>(null);
  const [mocks, setMocks] = useState<MockSummary[]>([]);
  const [checks, setChecks] = useState<CheckOverview[]>([]);
  const [builds, setBuilds] = useState<MachineOverview[]>([]);
  const [repairs, setRepairs] = useState<RepairOverview[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setDsa(await prepApi.dsa());
    } catch (e) {
      setError((e as Error).message);
    }
    api.getReviewQueue(1).then((q) => setReviewDue(Math.min(q.due, Math.max(0, q.dailyCap - q.reviewedToday))), () => setReviewDue(0));
    prepApi.drillStats().then(setDrills, () => setDrills(null));
    prepApi.mocks().then((m) => setMocks([...m.mocks].sort((a, b) => (a.planWeek ?? 99) - (b.planWeek ?? 99))), () => setMocks([]));
    prepApi.machines().then((m) => setBuilds(m.builds), () => setBuilds([]));
    prepApi.repairs().then((r) => setRepairs(r.projects), () => setRepairs([]));
    prepApi.checks().then((c) => setChecks(c.checks), () => setChecks([]));
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const due = useMemo(
    () =>
      (dsa?.patterns ?? [])
        .flatMap((p) => p.problems)
        .filter((p) => p.due && !p.retired)
        .sort((a, b) => (a.dueOn ?? "").localeCompare(b.dueOn ?? "")),
    [dsa],
  );
  const weakest = useMemo(
    () =>
      (drills?.patterns ?? [])
        .filter((p) => p.answered >= 3 && p.right < p.answered)
        .map((p) => ({ ...p, rate: p.right / p.answered }))
        .sort((a, b) => a.rate - b.rate)
        .slice(0, 3),
    [drills],
  );

  if (error) return <div className="learn-home plan-page"><p className="prep-error">{error}</p></div>;

  const cards = reviewDue ?? 0;
  const loaded = dsa !== null && reviewDue !== null;
  const dueParts = [due.length > 0 ? plural(due.length, "problem") : null, cards > 0 ? plural(cards, "card") : null].filter(Boolean);
  const dueMinutes = Math.round((due.length * RESOLVE_MINUTES + cards * CARD_MINUTES) / 5) * 5 || 5;
  const one = due.length + cards === 1;

  const checkItem = (c: CheckOverview): Item => ({ id: c.id, title: c.title, minutes: c.minutes, planWeek: c.planWeek, last: lastRun(c.runs[0]), route: { name: "check", id: c.id } });
  const groups: Group[] = [
    {
      title: "Mock interviews",
      note: "Full rounds on the clock, best with a colleague asking.",
      items: mocks.map((m) => {
        const run = m.runs[m.runs.length - 1];
        const score = run?.score?.peer ?? run?.score?.self ?? null;
        return {
          id: m.id,
          title: m.title.replace(/^Mock: b/, "B"),
          minutes: m.minutes,
          planWeek: m.planWeek,
          last: run && score !== null ? `Scored ${score} of 4 on ${day(run.startedOn)}` : lastRun(run),
          route: { name: "mock", id: m.id },
        };
      }),
    },
    {
      title: "Online assessments",
      note: "Two or three unseen problems in 90 minutes, then a look at where the time went.",
      items: checks.filter((c) => c.assessment).map(checkItem),
    },
    {
      title: "Machine coding",
      note: "An empty file, a brief and 90 minutes. Then questions about your own code.",
      items: builds.map((b) => ({ id: b.id, title: b.title, minutes: b.minutes, planWeek: b.planWeek, last: lastRun(b.runs[0]), route: { name: "machine", id: b.id } })),
    },
    {
      title: "Repair a project",
      note: "Download a small Python project with failing tests and fix it in your own editor.",
      link: { label: "Read the lesson first", go: () => onOpenGuide("repair-unknown-code") },
      items: repairs.map((p) => ({ id: p.id, title: p.title, minutes: p.minutes, planWeek: p.planWeek, last: lastRun(p.runs[0]), route: { name: "repair", id: p.id } })),
    },
    {
      title: "Timed checks",
      note: "Short tests that show how far you have come.",
      items: checks.filter((c) => !c.assessment).map(checkItem),
    },
  ];

  return (
    <div className="learn-home day-page practice">
      <div className="day-grid">
        <div className="day-main">
          <header>
            <h1 className="page-title">Practice</h1>
            <p className="page-sub">
              {!loaded
                ? "Loading what is due…"
                : dueParts.length > 0
                  ? `${dueParts.join(" and ")} ${one ? "is" : "are"} due today, about ${dueMinutes} minutes.`
                  : "Nothing is due today. A problem you log comes back 1, 3, 7 and 14 days later."}
            </p>
          </header>
          {(due.length > 0 || cards > 0) && (
            <section>
              <h2 className="day-h2">Due today</h2>
              <ul className="work-list">
                <AnimatePresence initial={false}>
                  {due.map((p) => (
                    <ProblemRow key={p.id} p={p} tags={dsa?.mistakeTags ?? []} onLogged={() => void load()} minutes={RESOLVE_MINUTES} />
                  ))}
                </AnimatePresence>
                {cards > 0 && (
                  <li className="work-row">
                    <span />
                    <div>
                      <div className="work-title">{plural(cards, "review card")}</div>
                      <div className="work-sub">From lessons you finished and lines you highlighted</div>
                    </div>
                    <span className="work-min">{Math.max(1, Math.round(cards * CARD_MINUTES))} min</span>
                    <div className="work-actions">
                      <button className="btn-secondary work-btn" onClick={() => onNavigate({ name: "review" })}>
                        Review
                      </button>
                    </div>
                  </li>
                )}
              </ul>
            </section>
          )}
          <div className="practice-groups">
            {groups.map((g) => (
              <PracticeGroup key={g.title} group={g} onNavigate={onNavigate} />
            ))}
          </div>
        </div>

        <aside className="day-side" aria-label="Quick practice">
          <section className="next-up">
            <h2>Name the pattern</h2>
            <p>Read a problem and pick its pattern before you think about code. About five minutes.</p>
            {weakest.length > 0 && <p className="practice-weak">You miss these most: {weakest.map((p) => p.title).join(", ")}.</p>}
            <div className="next-up-actions">
              <button className="btn-primary" onClick={() => onNavigate({ name: "patternDrill" })}>
                Start a drill
              </button>
            </div>
          </section>
          <section>
            <h2>What keeps going wrong</h2>
            {dsa && dsa.mistakes.length > 0 ? (
              <dl className="covered">
                {dsa.mistakes.slice(0, 4).map((m) => (
                  <div key={m.id}>
                    <dt>{m.label}</dt>
                    <dd>{times(m.count)}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="day-note">Pick the main mistake when you log a problem, and the ones you repeat show here.</p>
            )}
            <p className="day-note">
              <button className="link-btn" onClick={() => onNavigate({ name: "mistakes" })}>
                Open the mistake journal
              </button>
            </p>
          </section>
          <section>
            <h2>Behavioural rounds</h2>
            <p className="day-note">
              Most loops ask how you work as well as what you can build. Write six stories in your{" "}
              <button className="link-btn" onClick={() => onNavigate({ name: "stories" })}>
                story bank
              </button>
              , and learn to{" "}
              <button className="link-btn" onClick={() => onOpenGuide("project-walkthrough")}>
                explain a system you built
              </button>
              .
            </p>
          </section>
          <section>
            <h2>Cards and quick checks</h2>
            <p className="day-note">
              Every card and question in the course, whether it is due or not.{" "}
              <button className="link-btn" onClick={() => onNavigate({ name: "review", all: true })}>
                Browse them
              </button>
            </p>
          </section>
        </aside>
      </div>
    </div>
  );
};
