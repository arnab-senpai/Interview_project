import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { Group, Panel, Separator, useDefaultLayout } from "react-resizable-panels";
import { ArrowLeft, Check, Clock, ExternalLink, Highlighter, Layers, NotebookPen, Target, X } from "lucide-react";
import { api, type Highlight, type StudyNote } from "../api/client";
import { SourceNotes, type NoteRequest } from "./notes/SourceNotes";
import { SelectionNoteButton } from "./notes/SelectionNoteButton";
import { CardDialog, HighlightMenu, HighlightsPanel, PASSAGE_ANCHOR, useGuideHighlights } from "./notes/GuideHighlights";
import { ShelfLinks } from "./ShelfView";
import { SHELF_TYPES } from "../copy";
import { prepApi, type MistakeTag, type PrepGuide, type PrepProblem } from "../api/prep";
import { extractFigures, headingId, renderMarkdown, type Figure } from "../utils/markdown";
import { saveLastRead } from "../utils/lastRead";
import { LogAttemptButton, problemStatus } from "./PrepParts";
import { LessonBlockView } from "./chapter/LessonBlocks";
import { ExerciseProvider } from "./exercise/ExerciseContext";

const CodeBlock = lazy(() => import("./CodeBlock"));
const ConceptScene = lazy(() => import("./chapter/ConceptScene"));
const InteractiveLesson = lazy(() => import("./interactive/InteractiveLesson"));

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
  reading: "Reading",
};

/** "interactive" only exists on the guides that have an interactive lesson, and is where those open. */
type Layer = "interactive" | "learn" | "notes";

/**
 * A beginner lesson ends with an "## Interview notes" section, the short revision layer. Splits the body into
 * its Learn layer and that notes layer (null when the guide has only one layer).
 */
function splitLayers(body: string): { learn: string; notes: string } | null {
  const at = body.search(/^## Interview notes\s*$/m);
  if (at < 0) return null;
  return { learn: body.slice(0, at), notes: body.slice(at) };
}

<<<<<<< Updated upstream
const TRACK_LABEL: Record<PrepGuide["track"], string> = { dsa: "DSA", lld: "LLD", hld: "HLD", behavioral: "Behavioural", shelf: "Outside reading" };
=======
const TRACK_LABEL: Record<PrepGuide["track"], string> = { dsa: "DSA", lld: "LLD", hld: "HLD", behavioral: "Behavioural", cs: "Computer science", shelf: "Engineer's shelf" };
>>>>>>> Stashed changes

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

function figureKind(f: Figure): string {
  if (f.kind === "table") return "Table";
  if (f.kind === "scene") return "Step-through scene";
  const lang = f.lang ? f.lang[0].toUpperCase() + f.lang.slice(1) : "";
  return lang === "Text" || !lang ? "Diagram" : `${lang} code`;
}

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

/**
 * The top of an Engineer's shelf entry: where the original is, a "read it" mark, and a box to keep a line from it.
 * A kept line is a highlight with no place on this page; it can become a review card like any other.
 */
function ShelfSource({
  guide,
  onRead,
  onKeep,
  kept,
  onShowKept,
}: {
  guide: PrepGuide;
  onRead: (readOn: string | null) => void;
  onKeep: (text: string) => Promise<boolean>;
  kept: number;
  onShowKept: () => void;
}) {
  const r = guide.read!;
  const [busy, setBusy] = useState(false);
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const toggle = async () => {
    setBusy(true);
    try {
      const out = await prepApi.setShelfRead(guide.id, !guide.readOn);
      onRead(out.readOn);
    } finally {
      setBusy(false);
    }
  };
  const keep = async () => {
    if (!text.trim()) return;
    setBusy(true);
    try {
      if (await onKeep(text)) {
        setText("");
        setOpen(false);
      }
    } finally {
      setBusy(false);
    }
  };
  return (
    <section className="shelf-source card" aria-label="The original">
      <div className="shelf-source-main">
        <div className="shelf-source-who">
          <span className="shelf-type" data-type={r.type}>
            {SHELF_TYPES[r.type].label}
          </span>
          <span>
            {r.authors ? `${r.authors} · ` : ""}
            {r.publisher}
            {r.year ? ` · ${r.year}` : ""}
          </span>
        </div>
        <div className="shelf-source-btns">
          <a className="btn-primary" href={r.url} target="_blank" rel="noreferrer">
            <ExternalLink size={14} aria-hidden /> Read the original
          </a>
          <button className="btn-secondary" aria-pressed={Boolean(guide.readOn)} disabled={busy} onClick={toggle}>
            <Check size={14} aria-hidden /> {guide.readOn ? `Read on ${guide.readOn}` : "Mark as read"}
          </button>
        </div>
      </div>
      <p className="shelf-source-hint">
        Read this brief first, keep its questions in mind, then open the original. Highlight lines in the brief as usual; for a
        line from the original itself, paste it below and turn its key words into a card.
      </p>
      {open ? (
        <div className="shelf-keep">
          <label className="hl-card-label" htmlFor="shelf-keep-text">
            A line from the original, in its words
          </label>
          <textarea
            id="shelf-keep-text"
            className="hl-card-note"
            rows={3}
            maxLength={600}
            value={text}
            placeholder="Paste one or two sentences worth remembering"
            onChange={(e) => setText(e.target.value)}
          />
          <div className="shelf-keep-btns">
            <button className="link-btn" onClick={() => (setOpen(false), setText(""))}>
              Cancel
            </button>
            <button className="btn-primary" disabled={busy || text.trim().length < 2} onClick={keep}>
              <Layers size={14} aria-hidden /> Keep and make a card
            </button>
          </div>
        </div>
      ) : (
        <div className="shelf-keep-row">
          <button className="btn-secondary" onClick={() => setOpen(true)}>
            <Highlighter size={14} aria-hidden /> Keep a line from the original
          </button>
          {kept > 0 && (
            <button className="link-btn" onClick={onShowKept}>
              {kept} kept so far
            </button>
          )}
        </div>
      )}
    </section>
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
  const xwide = useWide("(min-width: 1280px)");
  const { defaultLayout, onLayoutChanged } = useDefaultLayout({ id: "systemcraft-guide-split", storage: safeStorage });
  const figLayout = useDefaultLayout({ id: "systemcraft-guide-figures", storage: safeStorage });
  const [paneTab, setPaneTab] = useState<"figures" | "apply" | "notes" | "highlights">("figures");
  const [hlOpen, setHlOpen] = useState(false);
  const [cardFor, setCardFor] = useState<Highlight | null>(null);
  // Notes on this guide: the list (for counts in the outline), a request to start one, and the sheet on smaller screens.
  const [notes, setNotes] = useState<StudyNote[]>([]);
  const [noteReq, setNoteReq] = useState<NoteRequest | null>(null);
  const [notesOpen, setNotesOpen] = useState(false);
  const clearNoteReq = useCallback(() => setNoteReq(null), []);
  const bodyRef = useRef<HTMLDivElement | null>(null);
  const [flash, setFlash] = useState<number | null>(null);
  // A figure chip picked in the text shows its section's figures until the reader moves to another section.
  const [focusSection, setFocusSection] = useState<number | null>(null);
  const paneRef = useRef<HTMLDivElement | null>(null);
  const [pickedLayer, setPickedLayer] = useState<Layer | null>(null);

  useEffect(() => {
    const l = safeStorage.getItem(`systemcraft-guide-layer:${guideId}`);
    setPickedLayer(l === "notes" || l === "learn" || l === "interactive" ? l : null);
  }, [guideId]);
  const interactive = !!guide?.interactive && (pickedLayer ?? "interactive") === "interactive";
  const layer = pickedLayer === "notes" ? "notes" : "learn"; // the text layer

  const pickLayer = (l: Layer) => {
    setPickedLayer(l);
    safeStorage.setItem(`systemcraft-guide-layer:${guideId}`, l);
    setActive(0);
    scrollRef.current?.scrollTo({ top: 0 });
  };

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
    setNotes([]);
    api.listNotes({ sourceKind: "guide", sourceId: guideId }).then(
      (r) => setNotes(r.notes),
      () => undefined,
    );
  }, [guideId]);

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

  const layers = useMemo(() => splitLayers(guide?.body ?? ""), [guide]);
  // The text on screen: the chosen layer of a two-layer lesson, or the whole guide.
  const body = layers ? layers[layer] : (guide?.body ?? "");

  const sections = useMemo(
    () => body.split("\n").filter((l) => l.startsWith("## ")).map((l) => l.slice(3).trim()),
    [body],
  );

  const figures = useMemo(() => extractFigures(body), [body]);
  // On a wide screen the figures leave the text and sit in a pane beside it, so the diagram stays in view.
  const pinFigures = xwide && figures.length > 0;
  const hl = useGuideHighlights(guideId, bodyRef, `${guideId}:${layer}:${pinFigures}:${guide ? 1 : 0}`);
  // In a two-layer lesson, a highlight in the layer not on screen is listed as being there, not as lost.
  const otherLayerSections = useMemo(() => {
    if (!layers) return new Set<string>();
    const other = layer === "learn" ? layers.notes : layers.learn;
    return new Set(other.split("\n").filter((l) => l.startsWith("## ")).map((l) => headingId(l.slice(3).trim())));
  }, [layers, layer]);
  const elsewhere = useCallback(
    (h: Highlight) =>
      h.anchor === PASSAGE_ANCHOR
        ? "From the original"
        : h.anchor && otherLayerSections.has(h.anchor)
          ? layer === "learn"
            ? "In Interview notes"
            : "In Learn it"
          : null,
    [otherLayerSections, layer],
  );

  // The figures for the section being read; a section without any keeps the last section's that had some.
  const paneFigures = useMemo(() => {
    const at = focusSection ?? active;
    for (let s = at; s >= -1; s--) {
      const f = figures.filter((x) => x.section === s);
      if (f.length) return { from: s, list: f };
    }
    // Nothing yet: show what is coming up, so the pane is never empty.
    const next = figures.find((x) => x.section > at);
    return next ? { from: next.section, list: figures.filter((x) => x.section === next.section) } : { from: at, list: [] as Figure[] };
  }, [figures, active, focusSection]);

  useEffect(() => {
    setFocusSection(null);
  }, [active]);

  useEffect(() => {
    paneRef.current?.scrollTo({ top: 0 });
  }, [paneFigures.from]);

  const showFigure = (n: number) => {
    setPaneTab("figures");
    if (figures[n] && figures[n].section !== active) setFocusSection(figures[n].section);
    setFlash(n);
    window.setTimeout(() => {
      document.getElementById(`guide-fig-${n}`)?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }, 0);
    window.setTimeout(() => setFlash((f) => (f === n ? null : f)), 1200);
  };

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
  }, [sections, wide, xwide, pinFigures, problems.length]);

  useEffect(() => {
    if (!guide || interactive) return;
    saveLastRead({ guideId: guide.id, title: guide.title, section: sections[active] ?? "", index: active, count: sections.length });
  }, [guide, interactive, sections, active]);

  const jump = (i: number) => {
    document.getElementById(headingId(sections[i]))?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const notesBySection = useMemo(() => {
    const m = new Map<string, number>();
    for (const n of notes) if (n.anchor) m.set(n.anchor, (m.get(n.anchor) ?? 0) + 1);
    return m;
  }, [notes]);
  const hlBySection = useMemo(() => {
    const m = new Map<string, number>();
    for (const h of hl.list) if (h.anchor && hl.placed.has(h.id)) m.set(h.anchor, (m.get(h.anchor) ?? 0) + 1);
    return m;
  }, [hl.list, hl.placed]);
  const sectionName = useCallback(
    (anchor: string) => sections.find((s) => headingId(s) === anchor),
    [sections],
  );

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!guide) return <div className="learn-home"><div className="learn-loading">Loading…</div></div>;

  if (interactive) {
    return (
      <Suspense fallback={<div className="learn-home"><div className="learn-loading">Loading…</div></div>}>
        <InteractiveLesson
          guideId={guide.id}
          title={guide.title}
          onBack={onBack}
          onText={pickLayer}
          finale={
            problems.length > 0 && (
              <section className="build-card">
                <h3>Keep going on LeetCode</h3>
                <ApplyList problems={problems} tags={tags} onLogged={() => loadProblems(guide)} />
              </section>
            )
          }
        />
      </Suspense>
    );
  }

  /** A ```scene fence names a scene the guide API sent along; an unknown id shows nothing rather than code. */
  const renderScene = (id: string, key?: string) => {
    const spec = guide.scenes?.[id];
    if (!spec) return null;
    return (
      <Suspense key={key ?? id} fallback={<div className="learn-loading">Loading scene…</div>}>
        <ConceptScene key={id} spec={spec} />
      </Suspense>
    );
  };

  const codeRenderer = (code: string, lang: string, key: string) =>
    lang === "scene" ? (
      renderScene(code.trim(), key)
    ) : (
      <Suspense key={key} fallback={<pre className="sc-code-plain">{code}</pre>}>
        <CodeBlock code={code} lang={lang} />
      </Suspense>
    );

  const pct = sections.length ? Math.round(((active + 1) / sections.length) * 100) : 0;

  /** Start a note, from picked text or the Notes button, in the pane on wide screens or the sheet otherwise. */
  const startNote = (quote?: string, anchor?: string) => {
    setNoteReq({ nonce: Date.now(), quote, anchor });
    if (pinFigures) setPaneTab("notes");
    else setNotesOpen(true);
  };
  const openNotes = () => (pinFigures ? setPaneTab("notes") : setNotesOpen(true));
  const openHighlights = () => (pinFigures ? setPaneTab("highlights") : setHlOpen(true));
  const highlightsPanel = (
    <HighlightsPanel
      hl={hl}
      sectionName={sectionName}
      elsewhere={layers || guide.read ? elsewhere : undefined}
      onShown={pinFigures ? undefined : () => setHlOpen(false)}
      onCard={(h) => {
        setHlOpen(false);
        setCardFor(h);
      }}
    />
  );
  const jumpTo = (anchor: string) => {
    setNotesOpen(false);
    window.setTimeout(() => document.getElementById(anchor)?.scrollIntoView({ behavior: "smooth", block: "start" }), 0);
  };
  const notesPanel = (
    <SourceNotes
      kind="guide"
      sourceId={guide.id}
      sourceTitle={guide.title}
      sectionName={sectionName}
      request={noteReq}
      onRequestHandled={clearNoteReq}
      onJump={jumpTo}
      onNotesChange={setNotes}
      emptyHint="Select any sentence in the guide and choose Note this, or write a note of your own."
    />
  );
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
              {notesBySection.get(headingId(s)) ? (
                <span className="guide-outline-notes" aria-label={`${notesBySection.get(headingId(s))} notes`} title="Your notes on this section">
                  <NotebookPen size={11} aria-hidden /> {notesBySection.get(headingId(s))}
                </span>
              ) : null}
              {hlBySection.get(headingId(s)) ? (
                <span className="guide-outline-notes guide-outline-hl" aria-label={`${hlBySection.get(headingId(s))} highlights`} title="Your highlights in this section">
                  <Highlighter size={11} aria-hidden /> {hlBySection.get(headingId(s))}
                </span>
              ) : null}
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );

  const article = (
    <article className="guide-article">
      <div className="guide-topbar">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <div className="guide-topbar-btns">
          <button className="btn-secondary guide-notes-btn" onClick={openHighlights}>
            <Highlighter size={14} aria-hidden /> {hl.list.length ? `Highlights · ${hl.list.length}` : "Highlights"}
          </button>
          <button className="btn-secondary guide-notes-btn" onClick={openNotes}>
            <NotebookPen size={14} aria-hidden /> {notes.length ? `Your notes · ${notes.length}` : "Take a note"}
          </button>
        </div>
      </div>
      <div className="learn-kicker">
        {TRACK_LABEL[guide.track]} · {guide.read ? SHELF_TYPES[guide.read.type].label : guide.kind === "primer" && !guide.patternId ? "Foundations" : KIND_LABEL[guide.kind]}
        <span className="prep-dates">
          <Clock size={12} aria-hidden />{" "}
          {guide.read
            ? `Brief ${guide.minutes} min · original about ${guide.read.minutes} min`
            : guide.track === "behavioral" || guide.track === "cs"
              ? `${guide.minutes} min`
              : `${guide.minutes} min · ${guide.language === "python" ? "Python" : "Java"}`}
        </span>
      </div>
      <h1 className="guide-title">{guide.title}</h1>
      <p className="guide-summary">{guide.summary}</p>
      {guide.read && (
        <ShelfSource
          guide={guide}
          onRead={(readOn) => setGuide((g) => (g ? { ...g, readOn } : g))}
          onKeep={async (text) => {
            const h = await hl.addPassage(text);
            if (h) setCardFor(h);
            return Boolean(h);
          }}
          kept={hl.list.filter((h) => h.anchor === PASSAGE_ANCHOR).length}
          onShowKept={openHighlights}
        />
      )}
      {guide.language === "java" && guide.javaReason && <p className="prep-java-why">Why Java: {guide.javaReason}</p>}
      {layers && (
        <>
          <div className="guide-layers" role="group" aria-label="Which layer to read">
            {guide.interactive && (
              <button className="guide-layer-btn" aria-pressed={false} onClick={() => pickLayer("interactive")}>
                Do it, step by step
              </button>
            )}
            <button className="guide-layer-btn" aria-pressed={layer === "learn"} onClick={() => pickLayer("learn")}>
              Learn it
            </button>
            <button className="guide-layer-btn" aria-pressed={layer === "notes"} onClick={() => pickLayer("notes")}>
              Interview notes
            </button>
          </div>
          <p className="guide-layer-hint">
            {layer === "learn"
              ? "The full lesson, step by step. Read it once, in order, and do the boxes."
              : "The short version for revision and the night before a round."}
          </p>
        </>
      )}
      {guide.kind === "problem" && (
        <p className="guide-tip">
          Try it yourself first, with the{" "}
          <button className="link-btn" onClick={() => onOpenGuide("lld-problem-template")}>
            seven-step template
          </button>{" "}
          and a timer. Read the reference after.
        </p>
      )}
      <div className="guide-body" ref={bodyRef}>
        <ExerciseProvider guideId={guide.id} exercises={guide.exercises}>
        {renderMarkdown(body, {
          headingIds: true,
          lesson: (block, key) => (
            <LessonBlockView key={key} block={block} guideId={guide.id} code={codeRenderer} />
          ),
          figure: pinFigures
            ? (n, key) => {
                const f = figures[n];
                if (!f) return null;
                const shown = paneTab === "figures" && paneFigures.list.some((x) => x.n === n);
                return (
                  <button key={key} className="guide-fig-chip" data-active={shown} onClick={() => showFigure(n)}>
                    <span aria-hidden>▸</span> Figure {n + 1} · {figureKind(f)}
                    <span className="guide-fig-where">{shown ? "on the right" : "show on the right"}</span>
                  </button>
                );
              }
            : undefined,
          code: codeRenderer,
        })}
        </ExerciseProvider>
      </div>
      <footer className="guide-sources">
        <div className="guide-sources-head">{guide.read ? "The original" : "Sources"} · link checked {guide.lastVerified}</div>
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
      {guide.track === "hld" && <ShelfLinks forRef={guide.id} onOpen={onOpenGuide} />}
      <SelectionNoteButton
        root={bodyRef}
        onNote={startNote}
        onHighlight={(r, a) => void hl.create(r, a)}
        onCard={async (r, a) => {
          const h = await hl.create(r, a);
          if (h) setCardFor(h);
        }}
      />
      <HighlightMenu hl={hl} onNote={(h) => startNote(h.quote, h.anchor ?? undefined)} onCard={setCardFor} />
      <CardDialog
        highlight={cardFor ? (hl.list.find((h) => h.id === cardFor.id) ?? cardFor) : null}
        onClose={() => setCardFor(null)}
        onSave={(cloze, note) => hl.saveCard(cardFor!.id, cloze, note)}
        onRemoveCard={() => hl.removeCard(cardFor!.id)}
      />
    </article>
  );

  const applyNote = <p className="apply-note">Open one on LeetCode, solve with a timer, then log how it went. Core problems first.</p>;

  const figurePane = (
    <div className="guide-pane">
      <div className="guide-pane-tabs" role="tablist" aria-label="Beside the text">
        <button role="tab" className="guide-pane-tab" aria-selected={paneTab === "figures"} onClick={() => setPaneTab("figures")}>
          Figures
        </button>
        {hasApply && (
          <button role="tab" className="guide-pane-tab" aria-selected={paneTab === "apply"} onClick={() => setPaneTab("apply")}>
            Apply it · {problems.length}
          </button>
        )}
        <button role="tab" className="guide-pane-tab" aria-selected={paneTab === "highlights"} onClick={() => setPaneTab("highlights")}>
          Highlights{hl.list.length ? ` · ${hl.list.length}` : ""}
        </button>
        <button role="tab" className="guide-pane-tab" aria-selected={paneTab === "notes"} onClick={() => setPaneTab("notes")}>
          Notes{notes.length ? ` · ${notes.length}` : ""}
        </button>
      </div>
      <div className="guide-pane-body" ref={paneRef} role="tabpanel">
        {paneTab === "notes" ? (
          notesPanel
        ) : paneTab === "highlights" ? (
          highlightsPanel
        ) : paneTab === "apply" && hasApply ? (
          <aside className="guide-apply" aria-label="Apply it now">
            {applyNote}
            <ApplyList problems={problems} tags={tags} onLogged={refreshProblems} />
          </aside>
        ) : (
          <>
            <p className="guide-pane-hint">
              {paneFigures.from === active || paneFigures.from < 0
                ? sections[active]
                  ? `Follows the section you are reading: ${sections[active]}`
                  : "Figures for the section you are reading"
                : paneFigures.from > active
                  ? `Coming up in ${sections[paneFigures.from]}`
                  : `From ${sections[paneFigures.from]}, the last section with a figure`}
            </p>
            {paneFigures.list.map((f) => (
              <figure key={f.n} id={`guide-fig-${f.n}`} className="guide-fig" data-flash={flash === f.n}>
                <figcaption className="guide-fig-label">
                  Figure {f.n + 1} · {figureKind(f)}
                </figcaption>
                {f.kind === "scene" ? (
                  renderScene(f.text)
                ) : f.kind === "code" ? (
                  <Suspense fallback={<pre className="sc-code-plain">{f.text}</pre>}>
                    <CodeBlock code={f.text} lang={f.lang} />
                  </Suspense>
                ) : (
                  renderMarkdown(f.text)
                )}
              </figure>
            ))}
          </>
        )}
      </div>
    </div>
  );

  const applyHead = (
    <div className="apply-head">
      <Target size={15} aria-hidden />
      <h2>Apply it now</h2>
    </div>
  );

  const highlightsSheet = (
    <Dialog.Root open={hlOpen} onOpenChange={setHlOpen}>
      <Dialog.Portal>
        <Dialog.Backdrop className="sc-backdrop" />
        <Dialog.Popup className="sc-sheet notes-sheet">
          <div className="sc-dialog-head">
            <Dialog.Title className="sc-dialog-title">Highlights in {guide.title}</Dialog.Title>
            <Dialog.Close className="icon-btn" aria-label="Close">
              <X size={14} />
            </Dialog.Close>
          </div>
          {highlightsPanel}
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );

  const notesSheet = (
    <Dialog.Root open={notesOpen} onOpenChange={setNotesOpen}>
      <Dialog.Portal>
        <Dialog.Backdrop className="sc-backdrop" />
        <Dialog.Popup className="sc-sheet notes-sheet">
          <div className="sc-dialog-head">
            <Dialog.Title className="sc-dialog-title">Notes on {guide.title}</Dialog.Title>
            <Dialog.Close className="icon-btn" aria-label="Close">
              <X size={14} />
            </Dialog.Close>
          </div>
          {notesPanel}
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );

  if (pinFigures) {
    return (
      <div className="guide-split">
        {outline && <aside className="guide-rail">{outline}</aside>}
        <Group className="guide-group" orientation="horizontal" defaultLayout={figLayout.defaultLayout} onLayoutChanged={figLayout.onLayoutChanged}>
          <Panel id="read" defaultSize="58" minSize="40">
            <div className="guide-scroll" ref={scrollRef}>
              {article}
            </div>
          </Panel>
          <Separator className="sc-sep" />
          <Panel id="figures" defaultSize="42" minSize="25" maxSize="60">
            {figurePane}
          </Panel>
        </Group>
      </div>
    );
  }

  if (wide) {
    return (
      <div className="guide-split">
        {notesSheet}
        {highlightsSheet}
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
      {notesSheet}
      {highlightsSheet}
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
