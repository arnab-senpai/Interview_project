import React, { useEffect, useMemo, useState } from "react";
import { BookMarked, Boxes, Code2, Compass, Flag, Layers, LibraryBig } from "lucide-react";
import { api, type CaseStudyIndexItem, type LessonIndexItem } from "../api/client";
import { prepApi, type PrepDsa, type PrepGuide, type PrepTask } from "../api/prep";
import type { StudyPathResponse } from "../content/types";
import { LIBRARY_EXTRAS, LIBRARY_TABS, levelLabel } from "../copy";
import type { LibraryTab } from "../router";

export type LibraryShelf = LibraryTab | "hld";

interface LibraryViewProps {
  /** "hld" lives at /learn: the plan's HLD tasks, layer by layer. */
  tab: LibraryShelf;
  onTab: (tab: LibraryShelf) => void;
  onOpenGuide: (id: string) => void;
  lessons: LessonIndexItem[];
  caseStudies: CaseStudyIndexItem[];
  onOpenChapter: (topicId: string) => void;
  onOpenDesign: (id: string) => void;
  /** A plan task's chapter (opens in the reader) and timed design write-up. */
  onOpenPlanTopic: (topicId: string) => void;
  onOpenPlanDesign: (designId: string) => void;
  /** What to show on the tabs that host an existing screen (guided designs, reading list, playground). */
  children?: React.ReactNode;
}

const TAB_ICONS: Record<LibraryShelf, typeof Layers> = {
  dsa: Code2,
  lld: Boxes,
  hld: Flag,
  topics: LibraryBig,
  designs: Layers,
  reading: BookMarked,
  playground: Compass,
};

type Level = "all" | "Beginner" | "Intermediate" | "Advanced";

interface TopicRow {
  id: string;
  title: string;
  meta: string;
  level: string;
  preview: boolean;
  open: () => void;
}

/** Browse everything once you know your way around. The path on Learn stays the way in for beginners. */
const cap = (x: string) => x.charAt(0).toUpperCase() + x.slice(1);

/** The plan's HLD tasks grouped the way the plan teaches them: basics, layer by layer, patterns, then timed designs. */
function hldGroups(tasks: PrepTask[]): Array<{ title: string; tasks: PrepTask[] }> {
  const groups = new Map<string, PrepTask[]>();
  const add = (k: string, t: PrepTask) => groups.set(k, [...(groups.get(k) ?? []), t]);
  for (const t of tasks) {
    const layer = /^Layer (\d+):/.exec(t.title);
    if (t.kind === "design") add("Timed designs", t);
    else if (layer) add(`Layer ${layer[1]}`, t);
    else if (t.week <= 1) add("Basics", t);
    else add("Patterns and cheat sheets", t);
  }
  const order = (k: string) => (k === "Basics" ? 0 : k.startsWith("Layer") ? Number(k.slice(6)) : k === "Patterns and cheat sheets" ? 50 : 60);
  return [...groups.entries()].sort((a, b) => order(a[0]) - order(b[0])).map(([title, list]) => ({ title, tasks: list }));
}

export const LibraryView: React.FC<LibraryViewProps> = ({ tab, onTab, onOpenGuide, lessons, caseStudies, onOpenChapter, onOpenDesign, onOpenPlanTopic, onOpenPlanDesign, children }) => {
  const [path, setPath] = useState<StudyPathResponse | null>(null);
  const [level, setLevel] = useState<Level>("all");
  const [dsa, setDsa] = useState<PrepDsa | null>(null);
  const [guides, setGuides] = useState<Array<Omit<PrepGuide, "body">> | null>(null);
  const [hld, setHld] = useState<PrepTask[] | null>(null);

  useEffect(() => {
    if ((tab === "hld" || tab === "designs") && !hld) prepApi.tasks("hld").then((r) => setHld(r.tasks), () => setHld([]));
  }, [tab, hld]);

  useEffect(() => {
    if (tab === "dsa" && !dsa) prepApi.dsa().then(setDsa, () => setDsa(null));
    if ((tab === "lld" || tab === "dsa") && !guides) prepApi.guides().then((g) => setGuides(g.guides), () => setGuides([]));
  }, [tab, dsa, guides]);

  useEffect(() => {
    if (tab !== "topics") return;
    api.getPath("start-here").then(setPath).catch(() => setPath(null));
  }, [tab]);

  const rows = useMemo<TopicRow[]>(() => {
    const out: TopicRow[] = [];
    const seen = new Set<string>();
    const lessonById = new Map(lessons.map((l) => [l.id, l]));
    for (const stage of path?.stages ?? []) {
      for (const ch of stage.chapters) {
        if (!ch.available) continue;
        seen.add(ch.topicId);
        const lesson = lessonById.get(ch.topicId);
        out.push({
          id: ch.topicId,
          title: ch.title,
          meta: `Chapter ${ch.number}${ch.minutes || lesson ? ` · ${ch.minutes ?? lesson?.estimatedMinutes} min` : ""}`,
          level: levelLabel(lesson?.difficulty) || (ch.number <= 3 ? "Beginner" : "Intermediate"),
          preview: ch.format !== "v2" || Boolean(ch.legacy),
          open: () => onOpenChapter(ch.topicId),
        });
      }
    }
    for (const l of lessons) {
      if (seen.has(l.id) || l.status !== "ready") continue;
      out.push({
        id: l.id,
        title: l.title,
        meta: `Topic · ${l.estimatedMinutes} min`,
        level: levelLabel(l.difficulty),
        preview: true,
        open: () => onOpenChapter(l.id),
      });
    }
    return out;
  }, [path, lessons, onOpenChapter]);

  const designs = caseStudies.filter((c) => c.status === "ready");
  const visible = level === "all" ? rows : rows.filter((r) => r.level === level);

  return (
    <div className="library-shell">
      <div className="library-tabs" role="tablist" aria-label="Library sections">
        {(Object.keys(LIBRARY_TABS) as LibraryShelf[]).map((t, i, all) => {
          const Icon = TAB_ICONS[t];
          const firstExtra = (LIBRARY_EXTRAS as readonly string[]).includes(t) && !(LIBRARY_EXTRAS as readonly string[]).includes(all[i - 1]);
          return (
            <React.Fragment key={t}>
              {firstExtra && <span className="library-filter" aria-hidden>Extras</span>}
              <button role="tab" aria-selected={tab === t} className="chip-btn" data-active={tab === t} onClick={() => onTab(t)}>
                <Icon size={12} /> {LIBRARY_TABS[t]}
              </button>
            </React.Fragment>
          );
        })}
        {tab === "topics" && (
          <label className="library-filter">
            <span>Level</span>
            <select id="library-level" value={level} onChange={(e) => setLevel(e.target.value as Level)}>
              <option value="all">All levels</option>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
          </label>
        )}
      </div>

      {tab === "dsa" ? (
        <div className="library-body">
          <p className="library-intro">Every pattern in the plan, in the order you meet it. Open a primer to read the templates and the problems that use them.</p>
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
      ) : tab === "hld" ? (
        <div className="library-body">
          <p className="library-intro">The HLD part of your 12-week plan: the basics, then the system one layer at a time, then timed designs.</p>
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
          {!hld && <div className="library-empty">Loading…</div>}
        </div>
      ) : tab === "topics" ? (
        <div className="library-body">
          <p className="library-intro">Every topic, for browsing. The HLD path lists them in your plan's order.</p>
          <div className="library-grid">
            {visible.map((r) => (
              <button key={r.id} className="library-card" onClick={r.open}>
                <span className="library-card-title">{r.title}</span>
                <span className="library-card-meta">
                  {r.meta}
                  {r.level ? ` · ${r.level}` : ""}
                  {r.preview && <span className="pill-preview">Preview</span>}
                </span>
              </button>
            ))}
            {visible.length === 0 && <div className="library-empty">No topics at this level yet.</div>}
          </div>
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
          <h2 className="library-group-title">Worked examples</h2>
          <p className="library-intro">Older step-by-step walkthroughs of classic designs, for reading after you've tried one yourself.</p>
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
