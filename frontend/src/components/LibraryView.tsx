import React, { useEffect, useMemo, useState } from "react";
import { Boxes, Code2, Cpu, Flag, Layers } from "lucide-react";
import { api, type CaseStudyIndexItem } from "../api/client";
import { prepApi, type PrepDsa, type PrepGuide, type PrepTask } from "../api/prep";
import type { StudyPathResponse } from "../content/types";
import { LIBRARY_TABS, levelLabel } from "../copy";
import type { LibraryTab } from "../router";

export type LibraryShelf = LibraryTab | "hld";

interface LibraryViewProps {
  /** "hld" lives at /learn: the plan's HLD tasks, layer by layer. */
  tab: LibraryShelf;
  onTab: (tab: LibraryShelf) => void;
  onOpenGuide: (id: string) => void;
  caseStudies: CaseStudyIndexItem[];
  onOpenChapter: (topicId: string) => void;
  onOpenDesign: (id: string) => void;
  /** A plan task's chapter (opens in the reader) and timed design write-up. */
  onOpenPlanTopic: (topicId: string) => void;
  onOpenPlanDesign: (designId: string) => void;
  /** What to show on the tabs that host another screen (guided designs; without a tab: DDIA summaries, old playground). */
  children?: React.ReactNode;
}

const TAB_ICONS: Record<keyof typeof LIBRARY_TABS, typeof Layers> = {
  dsa: Code2,
  lld: Boxes,
  hld: Flag,
  cs: Cpu,
  designs: Layers,
};

/** Browse everything once you know your way around. The path on Learn stays the way in for beginners. */
const cap = (x: string) => x.charAt(0).toUpperCase() + x.slice(1);

/** The plan's HLD tasks grouped the way the plan teaches them: basics, layer by layer, patterns, then timed designs. */
function hldGroups(tasks: PrepTask[]): Array<{ title: string; tasks: PrepTask[] }> {
  const groups = new Map<string, PrepTask[]>();
  const add = (k: string, t: PrepTask) => groups.set(k, [...(groups.get(k) ?? []), t]);
  for (const t of tasks) {
    const layer = /^Layer (\d+):/.exec(t.title);
    if (t.kind === "design") add("Timed designs", t);
    else if (t.short) add("Basics", t);
    else if (layer) add(`Layer ${layer[1]}`, t);
    else if (t.week <= 1) add("Basics", t);
    else add("Patterns and cheat sheets", t);
  }
  const order = (k: string) => (k === "Basics" ? 0 : k.startsWith("Layer") ? Number(k.slice(6)) : k === "Patterns and cheat sheets" ? 50 : 60);
  return [...groups.entries()].sort((a, b) => order(a[0]) - order(b[0])).map(([title, list]) => ({ title, tasks: list }));
}

export const LibraryView: React.FC<LibraryViewProps> = ({ tab, onTab, onOpenGuide, caseStudies, onOpenChapter, onOpenDesign, onOpenPlanTopic, onOpenPlanDesign, children }) => {
  const [path, setPath] = useState<StudyPathResponse | null>(null);
  const [dsa, setDsa] = useState<PrepDsa | null>(null);
  const [guides, setGuides] = useState<Array<Omit<PrepGuide, "body">> | null>(null);
  const [hld, setHld] = useState<PrepTask[] | null>(null);

  useEffect(() => {
    if ((tab === "hld" || tab === "designs") && !hld) prepApi.tasks("hld").then((r) => setHld(r.tasks), () => setHld([]));
  }, [tab, hld]);

  useEffect(() => {
    if (tab === "dsa" && !dsa) prepApi.dsa().then(setDsa, () => setDsa(null));
    if ((tab === "lld" || tab === "dsa" || tab === "cs") && !guides) prepApi.guides().then((g) => setGuides(g.guides), () => setGuides([]));
  }, [tab, dsa, guides]);

  useEffect(() => {
    if (tab !== "hld" || path) return;
    api.getPath("start-here").then(setPath).catch(() => setPath(null));
  }, [tab, path]);

  /** Chapters on the HLD path that no plan task opens (consistent hashing, locks, sagas): optional, so listed apart. */
  const extraChapters = useMemo(() => {
    if (!path || !hld) return [];
    const study = hld.filter((t) => t.kind !== "design");
    const inPlan = new Set(study.map((t) => t.topicId).filter(Boolean));
    const guidesInPlan = new Set(study.map((t) => t.guideId).filter(Boolean));
    return path.stages
      .flatMap((s) => s.chapters)
      .filter((c) =>
        c.format === "guide"
          ? !!c.linkId && !guidesInPlan.has(c.linkId)
          : c.format === "v2" && c.available && !inPlan.has(c.topicId),
      );
  }, [path, hld]);

  // A worked example whose design is also a timed write-up in the plan is the same design twice: keep the write-up.
  const timedTopics = new Set((hld ?? []).filter((t) => t.kind === "design").map((t) => t.topicId).filter(Boolean));
  const designs = hld ? caseStudies.filter((c) => c.status === "ready" && !timedTopics.has(c.id)) : [];

  return (
    <div className="library-shell">
      <div className="library-tabs" role="tablist" aria-label="Library sections">
        {(Object.keys(LIBRARY_TABS) as Array<keyof typeof LIBRARY_TABS>).map((t) => {
          const Icon = TAB_ICONS[t];
          return (
            <button key={t} role="tab" aria-selected={tab === t} className="chip-btn" data-active={tab === t} onClick={() => onTab(t)}>
              <Icon size={12} /> {LIBRARY_TABS[t]}
            </button>
          );
        })}
      </div>

      {tab === "dsa" ? (
        <div className="library-body">
          <p className="library-intro">Every pattern in the plan, in the order you meet it. Open a primer to read the templates and the problems that use them.</p>
          {(() => {
            const basics = (guides ?? []).filter((g) => g.track === "dsa" && !g.patternId);
            if (basics.length === 0) return null;
            return (
              <div className="library-group">
                <h2 className="library-group-title">Foundations</h2>
                <div className="library-grid">
                  {basics.map((g) => (
                    <button key={g.id} className="library-card" onClick={() => onOpenGuide(g.id)}>
                      <span className="library-card-title">{g.title}</span>
                      <span className="library-card-sig">{g.summary}</span>
                      <span className="library-card-meta">{g.minutes} min · Python</span>
                    </button>
                  ))}
                </div>
                <h2 className="library-group-title">Patterns</h2>
              </div>
            );
          })()}
          <div className="library-grid">
            {(dsa?.patterns ?? []).map((p) => {
              const solved = p.problems.filter((x) => x.attempts).length;
              const primer = p.primerId ?? guides?.find((g) => g.patternId === p.id)?.id ?? null;
              return (
                <button key={p.id} className="library-card" onClick={() => primer && onOpenGuide(primer)} disabled={!primer}>
                  <span className="library-card-title">{p.title}</span>
                  <span className="library-card-sig">{p.signal}</span>
                  <span className="library-card-meta">
                    Week {p.week} · {solved} of {p.problems.length} solved
                    {!primer && <span className="pill-preview">Primer coming</span>}
                  </span>
                </button>
              );
            })}
            {!dsa && <div className="library-empty">Loading patterns…</div>}
          </div>
        </div>
      ) : tab === "lld" ? (
        <div className="library-body">
          <p className="library-intro">Object-oriented basics first, then design patterns, then full problems worked with the seven-step template.</p>
          {(["chapter", "template", "problem"] as const).map((kind) => {
            const list = (guides ?? []).filter((g) => g.track === "lld" && g.kind === kind);
            if (list.length === 0) return null;
            return (
              <div key={kind} className="library-group">
                <h2 className="library-group-title">{kind === "chapter" ? "Chapters" : kind === "template" ? "Template" : "Problems"}</h2>
                <div className="library-grid">
                  {list.map((g) => (
                    <button key={g.id} className="library-card" onClick={() => onOpenGuide(g.id)}>
                      <span className="library-card-title">{g.title}</span>
                      <span className="library-card-sig">{g.summary}</span>
                      <span className="library-card-meta">
                        {g.minutes} min · {g.language === "java" ? "Java" : "Python"}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
          {!guides && <div className="library-empty">Loading…</div>}
        </div>
      ) : tab === "cs" ? (
        <div className="library-body">
          <p className="library-intro">Operating systems, databases and networks, as entry-level interviews and online assessments ask about them. SDE-1 plans include all three.</p>
          <div className="library-grid">
            {(guides ?? []).filter((g) => g.track === "cs").map((g) => (
              <button key={g.id} className="library-card" onClick={() => onOpenGuide(g.id)}>
                <span className="library-card-title">{g.title}</span>
                <span className="library-card-sig">{g.summary}</span>
                <span className="library-card-meta">{g.minutes} min</span>
              </button>
            ))}
          </div>
          {!guides && <div className="library-empty">Loading…</div>}
        </div>
      ) : tab === "hld" ? (
        <div className="library-body">
          <p className="library-intro">The HLD part of the syllabus: the basics, then the system one layer at a time, then timed designs.</p>
          {hldGroups(hld ?? []).map((g) => (
            <div key={g.title} className="library-group">
              <h2 className="library-group-title">{g.title}</h2>
              <div className="library-grid">
                {g.tasks.map((t) => {
                  const open = t.designId
                    ? () => onOpenPlanDesign(t.designId!)
                    : t.guideId
                    ? () => onOpenGuide(t.guideId!)
                    : t.topicId
                    ? () => onOpenPlanTopic(t.topicId!)
                    : null;
                  return (
                    <button key={t.id} className="library-card" onClick={() => open?.()} disabled={!open}>
                      <span className="library-card-title">{cap(t.title.replace(/^Layer \d+: /, "").replace(/^Timed design: /, ""))}</span>
                      <span className="library-card-meta">
                        Week {t.week} · {t.minutes} min{t.done ? " · Done" : ""}
                        {!open && <span className="pill-preview">Coming soon</span>}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
          {extraChapters.length > 0 && (
            <div className="library-group">
              <h2 className="library-group-title">Optional chapters</h2>
              <p className="library-intro">On the HLD path but not in your plan's weeks. Read them when a design needs them.</p>
              <div className="library-grid">
                {extraChapters.map((c) => (
                  <button
                    key={c.topicId}
                    className="library-card"
                    onClick={() => (c.format === "guide" && c.linkId ? onOpenGuide(c.linkId) : onOpenChapter(c.topicId))}
                  >
                    <span className="library-card-title">{c.title.replace(/^Layer \d+ · /, "")}</span>
                    <span className="library-card-meta">
                      Chapter {c.number}
                      {c.minutes ? ` · ${c.minutes} min` : ""}
                      {c.legacy && <span className="pill-preview">Preview</span>}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}
          <div className="library-group">
            <h2 className="library-group-title">Book notes</h2>
            <div className="library-grid">
              <button className="library-card" onClick={() => onTab("ddia")}>
                <span className="library-card-title">Designing Data-Intensive Applications, six chapter summaries</span>
                <span className="library-card-sig">
                  Our notes on storage, replication, partitioning, transactions and streams. Also shown at the end of the matching chapters.
                </span>
              </button>
            </div>
          </div>
          {!hld && <div className="library-empty">Loading…</div>}
        </div>
      ) : tab === "designs" && !children ? (
        <div className="library-body">
          <p className="library-intro">The plan's timed designs: write your answer against the clock, then compare with a reference and grade it.</p>
          <div className="library-group">
            <h2 className="library-group-title">Timed designs</h2>
            <div className="library-grid">
              {(hld ?? [])
                .filter((t) => t.kind === "design")
                .map((t) => (
                  <button key={t.id} className="library-card" onClick={() => t.designId && onOpenPlanDesign(t.designId)} disabled={!t.designId}>
                    <span className="library-card-title">{cap(t.title.replace(/^Timed design: /, "").replace(/, 45 minutes?$/, ""))}</span>
                    <span className="library-card-meta">
                      Week {t.week} · {t.minutes} min{t.done ? " · Done" : ""}
                      {!t.designId && <span className="pill-preview">Coming soon</span>}
                    </span>
                  </button>
                ))}
              {!hld && <div className="library-empty">Loading…</div>}
            </div>
          </div>
          {designs.length > 0 && <h2 className="library-group-title">Advanced worked examples</h2>}
          {designs.length > 0 && <p className="library-intro">Older walkthroughs of designs the plan doesn't time: larger systems for after the plan, or for a senior or staff loop.</p>}
          <div className="library-grid">
            {designs.map((c) => (
              <button key={c.id} className="library-card" onClick={() => onOpenDesign(c.id)}>
                <span className="library-card-title">{c.title.replace(/^Design (a |an )?/i, "")}</span>
                <span className="library-card-meta">
                  Worked example · {levelLabel(c.levelTag)} <span className="pill-preview">Preview</span>
                </span>
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="library-host">{children}</div>
      )}
    </div>
  );
};
