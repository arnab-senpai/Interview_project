import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { ArrowLeft, ExternalLink, X } from "lucide-react";
import { api, type Highlight, type StudyNote } from "../api/client";
import { SourceNotes, type NoteRequest } from "./notes/SourceNotes";
import { SelectionNoteButton } from "./notes/SelectionNoteButton";
import { CardDialog, HighlightMenu, HighlightsPanel, useGuideHighlights } from "./notes/GuideHighlights";
import { prepApi, type MistakeTag, type PrepGuide, type PrepProblem, type RetiredReading } from "../api/prep";
import { headingId, plainText, renderMarkdown } from "../utils/markdown";
import { clearLastRead, readLastRead, saveLastRead } from "../utils/lastRead";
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

const TRACK_LABEL: Record<PrepGuide["track"], string> = { dsa: "DSA", lld: "LLD", hld: "HLD", behavioral: "Behavioural", cs: "Computer science" };

function useWide(query = "(min-width: 1000px)"): boolean {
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

const NO_ANCHOR = "top";

/**
 * Where each of the learner's notes sits in the text: beside the paragraph its quote comes from, or under its
 * section's heading when it has no quote (or the text has changed since). Keys are a line's plain text or a heading id.
 */
function placeNotes(body: string, notes: StudyNote[]): Map<string, StudyNote[]> {
  const lines: Array<{ text: string; section: string }> = [];
  let section = NO_ANCHOR;
  let fenced = false;
  let block = false; // questions and exercises have no margin
  for (const raw of body.split("\n")) {
    if (!fenced && raw.trim().startsWith(":::")) block = !block;
    else if (block) continue;
    else if (raw.trim().startsWith("```")) fenced = !fenced;
    else if (!fenced && raw.startsWith("## ")) section = headingId(raw.slice(3).trim());
    else if (!fenced && raw.trim()) lines.push({ text: plainText(raw), section });
  }
  const spots = new Map<string, StudyNote[]>();
  for (const n of notes) {
    const quote = (n.quote ?? "").replace(/\s+/g, " ").trim().slice(0, 60);
    const hits = quote ? lines.filter((l) => l.text.includes(quote)) : [];
    const at = (hits.find((l) => l.section === n.anchor) ?? hits[0])?.text ?? n.anchor ?? NO_ANCHOR;
    spots.set(at, [...(spots.get(at) ?? []), n]);
  }
  return spots;
}

/** A primer, LLD chapter or LLD problem: its sections on the left, and one column with the text, the figures and the code. */
export const GuideView: React.FC<GuideViewProps> = ({ guideId, onBack, onOpenGuide }) => {
  const [guide, setGuide] = useState<PrepGuide | null>(null);
  const [retired, setRetired] = useState<RetiredReading | null>(null);
  const [problems, setProblems] = useState<PrepProblem[]>([]);
  const [tags, setTags] = useState<MistakeTag[]>([]);
  const [active, setActive] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [contentsOpen, setContentsOpen] = useState(false);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const wide = useWide();
  const [hlOpen, setHlOpen] = useState(false);
  const [cardFor, setCardFor] = useState<Highlight | null>(null);
  // Notes on this guide: the list (for counts in the outline), a request to start one, and the sheet on smaller screens.
  const [notes, setNotes] = useState<StudyNote[]>([]);
  const [noteReq, setNoteReq] = useState<NoteRequest | null>(null);
  const [notesOpen, setNotesOpen] = useState(false);
  const clearNoteReq = useCallback(() => setNoteReq(null), []);
  const bodyRef = useRef<HTMLDivElement | null>(null);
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
        if ("retired" in g) {
          setRetired(g);
          if (readLastRead()?.guideId === g.id) clearLastRead(); // Today must not offer to continue it
          return;
        }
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

  const hl = useGuideHighlights(guideId, bodyRef, `${guideId}:${layer}:${guide ? 1 : 0}`);
  // In a two-layer lesson, a highlight in the layer not on screen is listed as being there, not as lost.
  const otherLayerSections = useMemo(() => {
    if (!layers) return new Set<string>();
    const other = layer === "learn" ? layers.notes : layers.learn;
    return new Set(other.split("\n").filter((l) => l.startsWith("## ")).map((l) => headingId(l.slice(3).trim())));
  }, [layers, layer]);
  const elsewhere = useCallback(
    (h: Highlight) =>
      h.anchor && otherLayerSections.has(h.anchor)
        ? layer === "learn"
          ? "In Interview notes"
          : "In the lesson"
        : null,
    [otherLayerSections, layer],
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
    if (!guide || interactive) return;
    saveLastRead({ guideId: guide.id, title: guide.title, section: sections[active] ?? "", index: active, count: sections.length });
  }, [guide, interactive, sections, active]);

  const jump = (i: number) => {
    setContentsOpen(false);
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

  const spots = useMemo(() => placeNotes(body, notes), [body, notes]);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (retired)
    return (
      <div className="learn-home">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <h1 className="guide-title">{retired.title}</h1>
        <p className="guide-summary">
          Our brief on this reading is no longer in the app. Your notes, highlights and cards from it are still in Notes and Review.
        </p>
        <a className="link-btn" href={retired.url} target="_blank" rel="noreferrer">
          Read the original <ExternalLink size={13} aria-hidden />
        </a>
      </div>
    );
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

  /** Start a note, from picked text or the Notes button, in the side sheet. */
  const startNote = (quote?: string, anchor?: string) => {
    setNoteReq({ nonce: Date.now(), quote, anchor });
    setNotesOpen(true);
  };
  const highlightsPanel = (
    <HighlightsPanel
      hl={hl}
      sectionName={sectionName}
      elsewhere={layers ? elsewhere : undefined}
      onShown={() => setHlOpen(false)}
      onCard={(h) => {
        setHlOpen(false);
        setCardFor(h);
      }}
    />
  );
  const jumpTo = (anchor: string) => {
    setNotesOpen(false);
    setContentsOpen(false);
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

  const minutesLeft = Math.max(1, Math.round(guide.minutes * (1 - active / Math.max(1, sections.length))));
  const marks = (id: string) => {
    const n = notesBySection.get(id) ?? 0;
    const h = hlBySection.get(id) ?? 0;
    return [n && `${n} note${n === 1 ? "" : "s"}`, h && `${h} highlight${h === 1 ? "" : "s"}`].filter(Boolean).join(", ");
  };
  const outline = sections.length > 1 && (
    <nav className="guide-outline" aria-label="Sections">
      <ol>
        {sections.map((s, i) => (
          <li key={s}>
            <button aria-current={i === active ? "location" : undefined} onClick={() => jump(i)}>
              {s}
              {marks(headingId(s)) && <small>{marks(headingId(s))}</small>}
            </button>
          </li>
        ))}
        {hasApply && (
          <li>
            <button onClick={() => jumpTo("guide-problems")}>Problems to solve</button>
          </li>
        )}
      </ol>
    </nav>
  );

  const mine = (
    <div className="guide-mine">
      <button className="link-btn" onClick={() => (setContentsOpen(false), setNotesOpen(true))}>
        {notes.length ? `Your notes (${notes.length})` : "Take a note"}
      </button>
      <button className="link-btn" onClick={() => (setContentsOpen(false), setHlOpen(true))}>
        {hl.list.length ? `Your highlights (${hl.list.length})` : "Your highlights"}
      </button>
    </div>
  );

  /** The notes that belong beside a piece of text. Only shown where the page has a margin for them. */
  const marginNotes = (at: string[]) => {
    const here = at.flatMap((k) => spots.get(k) ?? []);
    if (!here.length) return null;
    return (
      <aside className="guide-margin" data-no-highlight aria-label="Your notes here">
        {here.map((n) => (
          <div key={n.topicId}>
            <strong>Your note</strong>
            {n.contentMd.trim() && renderMarkdown(n.contentMd)}
            <button className="link-btn" onClick={() => (setNoteReq({ nonce: Date.now(), open: n.topicId }), setNotesOpen(true))}>
              Edit
            </button>
          </div>
        ))}
      </aside>
    );
  };

  const facts = [
    `${TRACK_LABEL[guide.track]} ${(guide.kind === "primer" && !guide.patternId ? "Foundations" : KIND_LABEL[guide.kind]).toLowerCase()}`,
    `${guide.minutes} min`,
    guide.track === "behavioral" || guide.track === "cs" ? null : guide.language === "python" ? "Python" : "Java",
  ].filter(Boolean);

  const article = (
    <article className="guide-article">
      <header className="guide-head">
        {!wide && (
          <button className="link-btn guide-back" onClick={onBack}>
            <ArrowLeft size={14} aria-hidden /> Back
          </button>
        )}
        <p className="guide-facts">{facts.join(", ")}</p>
        <h1 className="guide-title">{guide.title}</h1>
        <p className="guide-summary">{guide.summary}</p>
        {guide.language === "java" && guide.javaReason && <p className="prep-java-why">Why Java: {guide.javaReason}</p>}
        {layers && (
          <div className="guide-layers" role="group" aria-label="How to read this lesson">
            {guide.interactive && (
              <button aria-pressed={false} onClick={() => pickLayer("interactive")}>
                Do it, step by step
              </button>
            )}
            <button aria-pressed={layer === "learn"} onClick={() => pickLayer("learn")}>
              Read it
            </button>
            <button aria-pressed={layer === "notes"} onClick={() => pickLayer("notes")}>
              Interview notes
            </button>
          </div>
        )}
        {layer === "notes" && layers && <p className="guide-tip">The short version, for revision and the night before a round.</p>}
        {guide.kind === "problem" && (
          <p className="guide-tip">
            Try it yourself first, with the{" "}
            <button className="link-btn" onClick={() => onOpenGuide("lld-problem-template")}>
              seven-step template
            </button>{" "}
            and a timer. Read the reference after.
          </p>
        )}
      </header>
      <div className="guide-body" ref={bodyRef}>
        {marginNotes([NO_ANCHOR])}
        <ExerciseProvider guideId={guide.id} exercises={guide.exercises}>
          {renderMarkdown(body, {
            headingIds: true,
            lesson: (block, key) => <LessonBlockView key={key} block={block} guideId={guide.id} code={codeRenderer} />,
            code: codeRenderer,
            margin: marginNotes,
          })}
        </ExerciseProvider>
      </div>
      {hasApply && (
        <section className="guide-problems" id="guide-problems" aria-labelledby="guide-problems-title">
          <h2 id="guide-problems-title">Problems to solve</h2>
          <p>Open one on LeetCode, solve it with a timer, then log how it went. Core problems first.</p>
          <ApplyList problems={problems} tags={tags} onLogged={() => loadProblems(guide)} />
        </section>
      )}
      <footer className="guide-sources">
        <h2>Sources</h2>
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
        <p>Links checked {guide.lastVerified}</p>
      </footer>
    </article>
  );

  const sheet = (open: boolean, onOpenChange: (open: boolean) => void, title: string, children: React.ReactNode) => (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Backdrop className="sc-backdrop" />
        <Dialog.Popup className="sc-sheet notes-sheet">
          <div className="sc-dialog-head">
            <Dialog.Title className="sc-dialog-title">{title}</Dialog.Title>
            <Dialog.Close className="icon-btn" aria-label="Close">
              <X size={14} />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );

  return (
    <div className="guide-split">
      {wide && (
        <aside className="guide-rail">
          <button className="link-btn guide-back" onClick={onBack}>
            <ArrowLeft size={14} aria-hidden /> Back
          </button>
          {outline}
          <p className="guide-left">{active >= sections.length - 1 ? "Last section" : `About ${minutesLeft} min left`}</p>
          {mine}
        </aside>
      )}
      <div className="guide-scroll" ref={scrollRef}>
        {article}
      </div>
      {!wide && (
        <div className="guide-bar" role="group" aria-label="This lesson">
          <button onClick={() => setContentsOpen(true)}>{sections.length > 1 ? `Contents, ${active + 1} of ${sections.length}` : "Contents"}</button>
          <button onClick={() => setNotesOpen(true)}>{notes.length ? `Notes (${notes.length})` : "Notes"}</button>
          {active < sections.length - 1 ? (
            <button onClick={() => jump(active + 1)}>Next part</button>
          ) : hasApply ? (
            <button onClick={() => jumpTo("guide-problems")}>Problems</button>
          ) : (
            <button onClick={onBack}>Finish</button>
          )}
        </div>
      )}
      {!wide &&
        sheet(
          contentsOpen,
          setContentsOpen,
          "Contents",
          <>
            {outline}
            {mine}
          </>,
        )}
      {sheet(notesOpen, setNotesOpen, "Your notes", notesPanel)}
      {sheet(hlOpen, setHlOpen, "Your highlights", highlightsPanel)}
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
    </div>
  );
};
