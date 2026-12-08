import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { Group, Panel, Separator, useDefaultLayout } from "react-resizable-panels";
import { ArrowLeft, Clock, Target, X } from "lucide-react";
import { prepApi, type MistakeTag, type PrepGuide, type PrepProblem } from "../api/prep";
import { headingId, renderMarkdown } from "../utils/markdown";
import { saveLastRead } from "../utils/lastRead";
import { LogAttemptButton, problemStatus } from "./PrepParts";

const CodeBlock = lazy(() => import("./CodeBlock"));

interface GuideViewProps {
  guideId: string;
  onBack: () => void;
  onOpenGuide: (id: string) => void;
}

const KIND_LABEL: Record<PrepGuide["kind"], string> = {
  primer: "Pattern primer",
  chapter: "Chapter",
  problem: "Problem",
  template: "Template",
};
const TRACK_LABEL: Record<PrepGuide["track"], string> = { dsa: "DSA", lld: "LLD", hld: "HLD" };

function useWide(query = "(min-width: 1100px)"): boolean {
  const [wide, setWide] = useState(() => typeof window !== "undefined" && window.matchMedia(query).matches);
  useEffect(() => {
    const m = window.matchMedia(query);
    const on = () => setWide(m.matches);
    m.addEventListener("change", on);
    return () => m.removeEventListener("change", on);
  }, [query]);
  return wide;
}

const safeStorage = {
  getItem: (k: string) => {
    try {
      return window.localStorage.getItem(k);
    } catch {
      return null;
    }
  },
  setItem: (k: string, v: string) => {
    try {
      window.localStorage.setItem(k, v);
    } catch {
      /* layout just isn't remembered */
    }
  },
};

/** The problems that use this primer's templates, so practice is one glance away from the reading. */
function ApplyList({ problems, tags, onLogged }: { problems: PrepProblem[]; tags: MistakeTag[]; onLogged: () => void }) {
  return (
    <ul className="apply-list">
      {problems.map((p) => {
        const status = problemStatus(p);
        return (
          <li key={p.id}>
            <div className="apply-main">
              <a href={p.url} target="_blank" rel="noreferrer" className="apply-title">
                {p.title}
              </a>
              <span className="apply-meta">
                <span className="prep-diff" data-d={p.difficulty}>
                  {p.difficulty}
                </span>
                {p.tier === "stretch" ? " stretch" : ""}
                {status ? ` · ${status}` : ""}
              </span>
            </div>
            <LogAttemptButton p={p} tags={tags} onLogged={onLogged} />
          </li>
        );
      })}
    </ul>
  );
}

/** A primer, LLD chapter or LLD problem: outline on the left, the reading, and "Apply it now" beside it. */
export const GuideView: React.FC<GuideViewProps> = ({ guideId, onBack, onOpenGuide }) => {
  const [guide, setGuide] = useState<PrepGuide | null>(null);
  const [problems, setProblems] = useState<PrepProblem[]>([]);
  const [tags, setTags] = useState<MistakeTag[]>([]);
  const [active, setActive] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [sheetOpen, setSheetOpen] = useState(false);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const wide = useWide();
  const { defaultLayout, onLayoutChanged } = useDefaultLayout({ id: "systemcraft-guide-split", storage: safeStorage });

  const loadProblems = useCallback(
    (g: PrepGuide) => {
      if (g.track !== "dsa" || !g.patternId) return;
      prepApi.dsa().then(
        (d) => {
          setTags(d.mistakeTags);
          const pat = d.patterns.find((p) => p.id === g.patternId);
          const list = pat ? [...pat.problems].sort((a, b) => (a.tier === b.tier ? 0 : a.tier === "core" ? -1 : 1)) : [];
          setProblems(list.slice(0, 8));
        },
        () => setProblems([]),
      );
    },
    [],
  );

  useEffect(() => {
    let cancelled = false;
    prepApi.guide(guideId).then(
      (g) => {
        if (cancelled) return;
        setGuide(g);
        loadProblems(g);
      },
      (e) => !cancelled && setError((e as Error).message),
    );
    return () => {
      cancelled = true;
    };
  }, [guideId, loadProblems]);

  const sections = useMemo(
    () => (guide?.body ?? "").split("\n").filter((l) => l.startsWith("## ")).map((l) => l.slice(3).trim()),
    [guide],
  );

  // Track the section in view: the last heading whose top has passed the upper third of the reading pane.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el || sections.length === 0) return;
    let frame = 0;
    const onScroll = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const top = el.getBoundingClientRect().top + el.clientHeight / 3;
        let idx = 0;
        sections.forEach((s, i) => {
          const h = document.getElementById(headingId(s));
          if (h && h.getBoundingClientRect().top <= top) idx = i;
        });
        if (el.scrollTop + el.clientHeight >= el.scrollHeight - 4) idx = sections.length - 1;
        setActive(idx);
      });
    };
    onScroll();
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      el.removeEventListener("scroll", onScroll);
    };
  }, [sections, wide, problems.length]);

  useEffect(() => {
    if (!guide) return;
    saveLastRead({ guideId: guide.id, title: guide.title, section: sections[active] ?? "", index: active, count: sections.length });
  }, [guide, sections, active]);

  const jump = (i: number) => {
    document.getElementById(headingId(sections[i]))?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!guide) return <div className="learn-home"><div className="learn-loading">Loading…</div></div>;

  const pct = sections.length ? Math.round(((active + 1) / sections.length) * 100) : 0;
  const hasApply = problems.length > 0;
  const refreshProblems = () => loadProblems(guide);

  const outline = sections.length > 1 && (
    <nav className="guide-outline" aria-label="Sections">
      <div className="guide-outline-head">
        <span>In this guide</span>
        <span className="today-meter-num">{pct}%</span>
      </div>
      <div className="today-progress" aria-hidden>
        <span style={{ width: `${pct}%` }} />
      </div>
      <ol>
        {sections.map((s, i) => (
          <li key={s}>
            <button className="guide-outline-item" data-state={i < active ? "done" : i === active ? "now" : "todo"} aria-current={i === active ? "location" : undefined} onClick={() => jump(i)}>
              {s}
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );

  const article = (
    <article className="guide-article">
      <button className="link-btn guide-back" onClick={onBack}>
        <ArrowLeft size={14} aria-hidden /> Back
      </button>
      <div className="learn-kicker">
        {TRACK_LABEL[guide.track]} · {KIND_LABEL[guide.kind]}
        <span className="prep-dates">
          <Clock size={12} aria-hidden /> {guide.minutes} min · {guide.language === "python" ? "Python" : "Java"}
        </span>
      </div>
      <h1 className="guide-title">{guide.title}</h1>
      <p className="guide-summary">{guide.summary}</p>
      {guide.language === "java" && guide.javaReason && <p className="prep-java-why">Why Java: {guide.javaReason}</p>}
      {guide.kind === "problem" && (
        <p className="guide-tip">
          Try it yourself first, with the{" "}
          <button className="link-btn" onClick={() => onOpenGuide("lld-problem-template")}>
            seven-step template
          </button>{" "}
          and a timer. Read the reference after.
        </p>
      )}
      <div className="guide-body">
        {renderMarkdown(guide.body, {
          headingIds: true,
          code: (code, lang, key) => (
            <Suspense key={key} fallback={<pre className="sc-code-plain">{code}</pre>}>
              <CodeBlock code={code} lang={lang} />
            </Suspense>
          ),
        })}
      </div>
      <footer className="guide-sources">
        <div className="guide-sources-head">Sources · checked {guide.lastVerified}</div>
        <ul>
          {guide.sources.map((s) => (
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
    </article>
  );

  const applyHead = (
    <div className="apply-head">
      <Target size={15} aria-hidden />
      <h2>Apply it now</h2>
    </div>
  );
  const applyNote = <p className="apply-note">Open one on LeetCode, solve with a timer, then log how it went. Core problems first.</p>;

  if (wide) {
    return (
      <div className="guide-split">
        {outline && <aside className="guide-rail">{outline}</aside>}
        {hasApply ? (
          <Group className="guide-group" orientation="horizontal" defaultLayout={defaultLayout} onLayoutChanged={onLayoutChanged}>
            <Panel id="read" defaultSize="70" minSize="45">
              <div className="guide-scroll" ref={scrollRef}>
                {article}
              </div>
            </Panel>
            <Separator className="sc-sep" />
            <Panel id="apply" defaultSize="30" minSize="20" maxSize="45">
              <aside className="guide-apply" aria-label="Apply it now">
                {applyHead}
                {applyNote}
                <ApplyList problems={problems} tags={tags} onLogged={refreshProblems} />
              </aside>
            </Panel>
          </Group>
        ) : (
          <div className="guide-scroll" ref={scrollRef}>
            {article}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="learn-home guide" ref={scrollRef}>
      {outline && <div className="guide-outline-narrow">{outline}</div>}
      {article}
      {hasApply && (
        <Dialog.Root open={sheetOpen} onOpenChange={setSheetOpen}>
          <Dialog.Trigger className="btn-primary guide-apply-fab">
            <Target size={14} aria-hidden /> Apply it now · {problems.length}
          </Dialog.Trigger>
          <Dialog.Portal>
            <Dialog.Backdrop className="sc-backdrop" />
            <Dialog.Popup className="sc-sheet">
              <div className="sc-dialog-head">
                <Dialog.Title className="sc-dialog-title">Apply it now</Dialog.Title>
                <Dialog.Close className="icon-btn" aria-label="Close">
                  <X size={14} />
                </Dialog.Close>
              </div>
              {applyNote}
              <ApplyList problems={problems} tags={tags} onLogged={refreshProblems} />
            </Dialog.Popup>
          </Dialog.Portal>
        </Dialog.Root>
      )}
    </div>
  );
};
