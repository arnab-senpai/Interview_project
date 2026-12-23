import React, { useCallback, useEffect, useState } from "react";
import type { CaseStudyIndexItem } from "../api/client";
import { prepApi, type CourseItem, type PrepCourse, type PrepDsa } from "../api/prep";
import { LIBRARY_TABS, levelLabel } from "../copy";
import type { LibraryTab, Route } from "../router";
import { ProblemRow } from "./PrepParts";

export type LibraryShelf = LibraryTab | "hld";

interface LibraryViewProps {
  /** "hld" lives at /learn: the system design lessons, layer by layer. */
  tab: LibraryShelf;
  onTab: (tab: LibraryShelf) => void;
  /** On the DSA tab: the pattern whose problems start open. */
  patternId?: string;
  caseStudies: CaseStudyIndexItem[];
  /** An older worked example. */
  onOpenDesign: (id: string) => void;
  onOpenTopic: (topicId: string) => void;
  onNavigate: (r: Route) => void;
  /** What to show on the tabs that host another screen (a worked example, the book notes, the old playground). */
  children?: React.ReactNode;
}

const INTRO: Record<keyof typeof LIBRARY_TABS, string> = {
  course: "",
  dsa: "Every pattern, in the order you meet it. Open one to read the lesson, or show its problems to log a result.",
  lld: "Object-oriented basics first, then design patterns, then full problems worked the way a round goes.",
  hld: "The basics first, then a request's path through the system, one layer at a time.",
  designs: "Write your answer against the clock, then compare it with a reference and grade it.",
  cs: "Operating systems, databases and networks as entry-level interviews ask about them, and the rounds where you talk about your own work.",
};

/** The path a request takes, which is the order the system design lessons follow. */
const LAYERS: Record<number, string> = {
  1: "Reaching the servers",
  2: "Load balancers and the gateway",
  3: "Services",
  4: "Caches",
  5: "Databases",
  6: "Queues and events",
  7: "Keeping it running",
};

const COLUMNS: Array<{ track: CourseItem["track"]; name: string }> = [
  { track: "dsa", name: LIBRARY_TABS.dsa },
  { track: "lld", name: LIBRARY_TABS.lld },
  { track: "hld", name: LIBRARY_TABS.hld },
  { track: "design", name: LIBRARY_TABS.designs },
];

const scrollTo = (el: HTMLElement | null) => el?.scrollIntoView({ block: "center" });

/** On a phone the tabs scroll sideways: bring the current one into view. */
const showTab = (el: HTMLElement | null) => {
  const bar = el?.parentElement;
  if (el && bar && el.offsetLeft + el.offsetWidth > bar.offsetLeft + bar.clientWidth) bar.scrollLeft = el.offsetLeft - bar.offsetLeft - 20;
};

type Open = (i: CourseItem) => void;

/** How far along an item is, or how long it takes. */
function amount(i: CourseItem): string {
  if (i.kind === "pattern") return `${i.solved} of ${i.total}`;
  return i.done ? "Done" : `${i.minutes} min`;
}

/** Lessons in week order, the ones outside the plan last. */
const byWeek = (items: CourseItem[]) => [...items].sort((a, b) => (a.week ?? 99) - (b.week ?? 99));

const canOpen = (i: CourseItem) => Boolean(i.guideId || i.topicId || i.designId || i.machineId);

function CourseTable({ course, onOpen }: { course: PrepCourse; onOpen: Open }) {
  const weeks: Array<number | null> = Array.from({ length: course.weeks }, (_, k) => k + 1);
  const shown = course.items.filter((i) => COLUMNS.some((c) => c.track === i.track));
  const rows = [...weeks, null].map((week) => ({ week, items: shown.filter((i) => i.week === week) }));
  return (
    <table className="course-table">
      <colgroup>
        <col />
        {COLUMNS.map((c) => (
          <col key={c.track} />
        ))}
      </colgroup>
      <thead>
        <tr>
          <th scope="col">Week</th>
          {COLUMNS.map((c) => (
            <th key={c.track} scope="col">
              {c.name}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows
          .filter((r) => r.items.length > 0)
          .map((r) => {
            const now = r.week !== null && r.week === course.currentWeek;
            return (
              <tr key={r.week ?? "rest"} data-now={now || undefined}>
                <th scope="row">
                  {r.week === null ? (course.hasPlan ? "Not in your plan" : "Extra") : `Week ${r.week}`}
                  {now && <span>This week</span>}
                  {r.week === null && <span>For when you have time</span>}
                </th>
                {COLUMNS.map((c) => {
                  const list = r.items.filter((i) => i.track === c.track).sort((a, b) => Number(a.kind === "pattern") - Number(b.kind === "pattern"));
                  return (
                    <td key={c.track} data-empty={list.length === 0 || undefined}>
                      {list.length > 0 && (
                        <>
                          <h2>{c.name}</h2>
                          <ul>
                            {list.map((i) => (
                              <li key={i.id}>
                                <button className="course-link" onClick={() => onOpen(i)}>
                                  <span>{i.title}</span>
                                  <span>
                                    {amount(i)}
                                    {i.kind === "pattern" && <span className="visually-hidden"> problems solved</span>}
                                  </span>
                                </button>
                              </li>
                            ))}
                          </ul>
                        </>
                      )}
                    </td>
                  );
                })}
              </tr>
            );
          })}
      </tbody>
    </table>
  );
}

function LessonRow({ item, hasPlan, onOpen }: { item: CourseItem; hasPlan: boolean; onOpen: Open }) {
  return (
    <button className="lesson-row" onClick={() => onOpen(item)}>
      <span>
        <span className="lesson-name">{item.title}</span>
        {item.summary && <span className="lesson-about">{item.summary}</span>}
      </span>
      <span className="lesson-fact">{item.week ? `Week ${item.week}` : hasPlan ? "Not in plan" : "Extra"}</span>
      <span className="lesson-fact">
        {amount(item)}
        {item.kind === "pattern" && " solved"}
      </span>
    </button>
  );
}

function Group({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) {
  return (
    <section className="lesson-group">
      <h2 className="day-h2">{title}</h2>
      {note && <p className="day-note">{note}</p>}
      <ul className="lesson-rows">{children}</ul>
    </section>
  );
}

/** Everything there is to learn: the whole course by week, or one track at a time. */
export const LibraryView: React.FC<LibraryViewProps> = ({ tab, onTab, patternId, caseStudies, onOpenDesign, onOpenTopic, onNavigate, children }) => {
  const [course, setCourse] = useState<PrepCourse | null>(null);
  const [dsa, setDsa] = useState<PrepDsa | null>(null);
  const [failed, setFailed] = useState(false);
  const [openPatterns, setOpenPatterns] = useState<string[]>(patternId ? [patternId] : []);
  const hosted = Boolean(children);

  const load = useCallback(() => {
    setFailed(false);
    prepApi.course().then(setCourse, () => setFailed(true));
    if (tab === "dsa") prepApi.dsa().then(setDsa, () => setFailed(true));
  }, [tab]);
  useEffect(() => {
    if (!hosted) load();
  }, [hosted, load]);

  /** The tab a hosted screen was opened from. */
  const current: LibraryShelf = tab === "ddia" ? "hld" : tab;
  const nav = (
    <nav className="library-nav" aria-label="Library">
      {(Object.keys(LIBRARY_TABS) as Array<keyof typeof LIBRARY_TABS>).map((t) => (
        <button key={t} ref={current === t ? showTab : undefined} aria-current={current === t ? "page" : undefined} onClick={() => onTab(t)}>
          {LIBRARY_TABS[t]}
        </button>
      ))}
    </nav>
  );

  if (hosted || tab === "ddia" || tab === "playground") {
    return (
      <div className="library-shell library-host-shell">
        {nav}
        <div className="library-host">{children}</div>
      </div>
    );
  }

  const togglePattern = (id: string) => setOpenPatterns((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));

  const open: Open = (i) => {
    if (i.machineId) onNavigate({ name: "machine", id: i.machineId });
    else if (i.designId) onNavigate({ name: "design", id: i.designId });
    else if (i.guideId) onNavigate({ name: "guide", id: i.guideId });
    else if (i.topicId) onOpenTopic(i.topicId);
    // A pattern with no lesson yet: its problems are what there is to open.
    else onNavigate({ name: "library", tab: "dsa", id: i.id });
  };

  const items = byWeek(course?.items ?? []);
  const of = (track: CourseItem["track"], kind?: CourseItem["kind"]) => items.filter((i) => i.track === track && (!kind || i.kind === kind));
  const rows = (list: CourseItem[]) =>
    list.map((i) => (
      <li key={i.id}>
        <LessonRow item={i} hasPlan={Boolean(course?.hasPlan)} onOpen={open} />
      </li>
    ));

  const courseIntro = course
    ? `${course.hasPlan ? `Your ${course.weeks}-week plan` : `The full ${course.weeks}-week course`}, and what each week covers. DSA patterns count the problems you have solved, and the rest show minutes.`
    : "";

  const body = () => {
    if (!course) return null;
    if (tab === "course") {
      return (
        <>
          <CourseTable course={course} onOpen={open} />
          <Group title={LIBRARY_TABS.cs}>{rows([...of("cs"), ...of("behavioral")])}</Group>
        </>
      );
    }
    if (tab === "dsa") {
      return (
        <>
          <Group title="Foundations">
            {of("dsa", "lesson").map((i) => (
              <li key={i.id} className="pattern-row">
                <LessonRow item={i} hasPlan={course.hasPlan} onOpen={open} />
              </li>
            ))}
          </Group>
          <Group title="Patterns">
            {of("dsa", "pattern").map((i) => {
              const shown = openPatterns.includes(i.id);
              const problems = dsa?.patterns.find((p) => p.id === i.id)?.problems ?? [];
              return (
                <li key={i.id} ref={i.id === patternId ? scrollTo : undefined}>
                  <div className="pattern-row">
                    <LessonRow item={i} hasPlan={course.hasPlan} onOpen={canOpen(i) ? open : () => togglePattern(i.id)} />
                    <button className="link-btn" aria-expanded={shown} aria-label={`${shown ? "Hide" : "Show"} the problems for ${i.title}`} onClick={() => togglePattern(i.id)}>
                      {shown ? "Hide problems" : "Show problems"}
                    </button>
                  </div>
                  {shown && (
                    <ul className="work-list">
                      {problems.map((p) => (
                        <ProblemRow key={p.id} p={p} tags={dsa?.mistakeTags ?? []} onLogged={load} />
                      ))}
                    </ul>
                  )}
                </li>
              );
            })}
          </Group>
        </>
      );
    }
    if (tab === "lld") {
      return (
        <>
          <Group title="Lessons">{rows(of("lld", "lesson"))}</Group>
          <Group title="Problems">{rows(of("lld", "problem"))}</Group>
        </>
      );
    }
    if (tab === "hld") {
      const lessons = of("hld");
      // The basics come before the first layer; lessons without a layer after that draw on all of them.
      const firstLayer = Math.min(...course.items.filter((i) => i.track === "hld" && i.layer).map((i) => course.items.indexOf(i)));
      const loose = lessons.filter((i) => !i.layer);
      const basics = loose.filter((i) => course.items.indexOf(i) < firstLayer || i.guideId === "hld-request-path-tour");
      return (
        <>
          <Group title="Basics">{rows(basics)}</Group>
          {Object.entries(LAYERS).map(([n, title]) => {
            const list = lessons.filter((i) => i.layer === Number(n));
            return list.length > 0 && <Group key={n} title={title}>{rows(list)}</Group>;
          })}
          <Group title="Patterns and revision">{rows(loose.filter((i) => !basics.includes(i)))}</Group>
          <Group title="Book notes">
            <li>
              <button className="lesson-row" onClick={() => onTab("ddia")}>
                <span>
                  <span className="lesson-name">Designing Data-Intensive Applications</span>
                  <span className="lesson-about">Our summaries of six chapters: storage, replication, partitioning, transactions and streams.</span>
                </span>
              </button>
            </li>
          </Group>
        </>
      );
    }
    if (tab === "designs") {
      // An older example of a design that is also timed is the same design twice: list the timed one.
      const timed = new Set(of("design").flatMap((i) => [i.topicId, i.designId]));
      const older = caseStudies.filter((c) => c.status === "ready" && !timed.has(c.id));
      return (
        <>
          <Group title="Against the clock">{rows(of("design"))}</Group>
          {older.length > 0 && (
            <Group title="Older worked examples" note="Larger systems to read through, for after the plan or for a senior loop. They still use the first version of our lesson page.">
              {older.map((c) => (
                <li key={c.id}>
                  <button className="lesson-row" onClick={() => onOpenDesign(c.id)}>
                    <span className="lesson-name">{c.title.replace(/^Design (a |an )?/i, "")}</span>
                    <span className="lesson-fact">{levelLabel(c.levelTag)}</span>
                  </button>
                </li>
              ))}
            </Group>
          )}
        </>
      );
    }
    return (
      <>
        <Group title="Computer science">{rows(of("cs"))}</Group>
        <Group title="Talking about your work">{rows(of("behavioral"))}</Group>
      </>
    );
  };

  return (
    <div className="learn-home plan-page library-page">
      <header>
        <h1 className="page-title">{tab === "course" ? "The whole course" : LIBRARY_TABS[tab]}</h1>
        <p className="page-sub">{tab === "course" ? courseIntro : INTRO[tab]}</p>
        {nav}
      </header>
      {failed && !course ? (
        <p className="day-note library-wait" role="alert">
          The course didn't load.{" "}
          <button className="link-btn" onClick={load}>
            Try again
          </button>
        </p>
      ) : (
        body() ?? <p className="day-note library-wait">Loading the course…</p>
      )}
    </div>
  );
};
