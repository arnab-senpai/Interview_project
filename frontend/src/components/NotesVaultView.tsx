import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { ArrowUpRight, Compass, Download, Highlighter, Layers, Pin, Plus, Search, Trash2 } from "lucide-react";
import { api, type NotebookItem, type NoteSourceKind } from "../api/client";
import type { Route } from "../router";
import { TagInput } from "./notes/TagInput";
import { notePreview, noteWhen } from "./notes/notePreview";
import { NotesSheetButton } from "./notes/NotesSheetButton";
import { BlankedQuote } from "./notes/GuideHighlights";
import { saveStatusText, useAutosave } from "./notes/useAutosave";

const NoteEditor = lazy(() => import("./notes/NoteEditor"));

interface NotesVaultViewProps {
  topicMetaById: Record<string, { title: string; ready: boolean; kind: "lesson" | "case_study" }>;
  onOpenTopic: (topicId: string) => void;
  onNavigate: (route: Route) => void;
  onDataChanged: () => void;
}

type From = "all" | "pinned" | "highlight" | "guide" | "problem" | "day" | "attempt" | "loose" | "story" | "topic";
type Track = "all" | "dsa" | "lld" | "hld";

const FROM: { id: From; label: string }[] = [
  { id: "all", label: "All notes" },
  { id: "pinned", label: "Pinned" },
  { id: "highlight", label: "Highlights" },
  { id: "guide", label: "Lessons" },
  { id: "problem", label: "Problems" },
  { id: "day", label: "Plan days" },
  { id: "attempt", label: "Attempt notes" },
  { id: "loose", label: "Loose notes" },
  { id: "story", label: "Your stories" },
  { id: "topic", label: "Older lessons" },
];
const TRACKS: { id: Track; label: string }[] = [
  { id: "all", label: "All tracks" },
  { id: "dsa", label: "DSA" },
  { id: "lld", label: "LLD" },
  { id: "hld", label: "HLD" },
];
const KIND_WORD: Record<NoteSourceKind, string> = { guide: "Lesson", problem: "Problem", day: "Plan day", topic: "Lesson", loose: "Loose note" };
/** A story from the story bank. It is saved under its own key, like the notes of the older lessons. */
const isStory = (i: NotebookItem) => i.sourceKind === "topic" && !!i.sourceId?.startsWith("story-");
const kindWord = (i: NotebookItem) => (isStory(i) ? "Story" : KIND_WORD[i.sourceKind]);

function inFrom(i: NotebookItem, f: From): boolean {
  switch (f) {
    case "all":
      return true;
    case "pinned":
      return i.pinned;
    case "attempt":
      return i.type === "attempt";
    case "highlight":
      return i.type === "highlight";
    case "story":
      return isStory(i);
    default:
      return i.type === "note" && i.sourceKind === f && !(f === "topic" && isStory(i));
  }
}

/** Monday 00:00 local of the week a time falls in. */
function weekStart(d: Date): number {
  if (Number.isNaN(d.getTime())) return 0;
  const m = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  m.setDate(m.getDate() - ((m.getDay() + 6) % 7));
  return m.getTime();
}

function weekLabel(start: number, now = new Date()): string {
  const thisWeek = weekStart(now);
  if (start === thisWeek) return "This week";
  const last = new Date(thisWeek);
  last.setDate(last.getDate() - 7);
  if (start === last.getTime()) return "Last week";
  const d = new Date(start);
  return `Week of ${d.toLocaleDateString(undefined, { day: "numeric", month: "short", ...(d.getFullYear() !== now.getFullYear() ? { year: "numeric" } : {}) })}`;
}

/** Wrap each search word in <mark> inside plain text. */
function highlight(text: string, words: string[]): React.ReactNode {
  if (!words.length) return text;
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  return text.split(re).map((part, i) => (i % 2 ? <mark key={i}>{part}</mark> : <React.Fragment key={i}>{part}</React.Fragment>));
}

function downloadMarkdown(title: string, key: string, md: string) {
  const blob = new Blob([`# ${title}\n\n${md}`], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${key}.md`;
  a.click();
  URL.revokeObjectURL(url);
}

type Draft = Pick<NotebookItem, "key" | "title" | "text" | "tags" | "pinned">;

/** The Notes tab: every note and attempt note, by week, with filters, search, and the open note beside them. */
export const NotesVaultView: React.FC<NotesVaultViewProps> = ({ topicMetaById, onOpenTopic, onNavigate, onDataChanged }) => {
  const [items, setItems] = useState<NotebookItem[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [query, setQuery] = useState("");
  const [searched, setSearched] = useState<string[] | null>(null);
  const [from, setFrom] = useState<From>("all");
  const [track, setTrack] = useState<Track>("all");
  const [selected, setSelected] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const draftRef = useRef<Draft | null>(null);
  draftRef.current = draft;
  /** The note made a moment ago: its editor takes the cursor, so typing goes into it. */
  const [fresh, setFresh] = useState<string | null>(null);
  const creating = useRef(false);
  const onDataChangedRef = useRef(onDataChanged);
  onDataChangedRef.current = onDataChanged;

  const patchItem = (key: string, patch: Partial<NotebookItem>) =>
    setItems((prev) => prev.map((i) => (i.key === key ? { ...i, ...patch } : i)));

  const save = useCallback(async (d: Draft) => {
    const res = await api.saveNote(d.key, { title: d.title.trim() || "Untitled note", contentMd: d.text, tags: d.tags, pinned: d.pinned });
    patchItem(d.key, { updatedAt: res.note.updatedAt });
    onDataChangedRef.current();
  }, []);
  const autosave = useAutosave(save);

  const load = useCallback(async (q: string) => {
    try {
      const res = await api.notebook(q);
      setItems(res.items);
      setSearched(q.trim() ? q.toLowerCase().split(/\W+/).filter(Boolean) : null);
      return res.items;
    } catch {
      toast.error("Couldn't load your notes.");
      return [];
    } finally {
      setLoaded(true);
    }
  }, []);

  const select = useCallback(
    async (item: NotebookItem | null) => {
      await autosave.flush().catch(() => undefined);
      setSelected(item?.key ?? null);
      setDraft(item && item.type === "note" ? { key: item.key, title: item.title, text: item.text, tags: item.tags, pinned: item.pinned } : null);
    },
    [autosave],
  );

  useEffect(() => {
    void load("").then((list) => {
      const first = list.find((i) => i.type === "note") ?? list[0];
      if (first) void select(first);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Search on the server a moment after typing stops.
  const firstQuery = useRef(true);
  useEffect(() => {
    if (firstQuery.current) {
      firstQuery.current = false;
      return;
    }
    const t = window.setTimeout(() => {
      void autosave
        .flush()
        .catch(() => undefined)
        .then(() => load(query));
    }, 250);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query]);

  const update = (patch: Partial<Draft>, now = false) => {
    const cur = draftRef.current;
    if (!cur) return;
    const next = { ...cur, ...patch };
    draftRef.current = next;
    setDraft(next);
    patchItem(next.key, patch);
    autosave.schedule(next);
    if (now) void autosave.flush().catch(() => undefined);
  };

  const shown = useMemo(() => items.filter((i) => inFrom(i, from) && (track === "all" || i.track === track)), [items, from, track]);
  const counts = useMemo(() => {
    const c = {} as Record<From, number>;
    for (const f of FROM) c[f.id] = items.filter((i) => inFrom(i, f.id) && (track === "all" || i.track === track)).length;
    return c;
  }, [items, track]);
  const groups = useMemo(() => {
    if (searched) return [{ label: shown.length === 1 ? "1 match" : `${shown.length} matches`, list: shown }];
    const out: { label: string; list: NotebookItem[] }[] = [];
    const pinned = shown.filter((i) => i.pinned);
    if (pinned.length && from !== "pinned") out.push({ label: "Pinned", list: pinned });
    let cur: { start: number; list: NotebookItem[] } | null = null;
    for (const i of shown) {
      if (i.pinned && from !== "pinned") continue;
      const s = weekStart(new Date(i.updatedAt));
      if (!cur || cur.start !== s) {
        cur = { start: s, list: [] };
        out.push({ label: weekLabel(s), list: cur.list });
      }
      cur.list.push(i);
    }
    return out;
  }, [shown, searched, from]);
  const allTags = useMemo(() => [...new Set(items.flatMap((i) => i.tags))].sort(), [items]);
  // The open note stays open while a search or filter hides it from the list.
  const lastCurrent = useRef<NotebookItem | null>(null);
  const found = items.find((i) => i.key === selected) ?? null;
  if (found) lastCurrent.current = found;
  const current = found ?? (selected && lastCurrent.current?.key === selected ? lastCurrent.current : null);

  const createNote = async () => {
    // A second press (or a space typed before the editor opens) must not make another empty note.
    if (creating.current) return;
    creating.current = true;
    try {
      await openNewNote();
    } catch {
      toast.error("Couldn't make a new note. Try again.");
    } finally {
      creating.current = false;
    }
  };

  const openNewNote = async () => {
    await autosave.flush().catch(() => undefined);
    const res = await api.createNote({ sourceKind: "loose", title: "Untitled note", contentMd: "" });
    const item: NotebookItem = {
      type: "note", key: res.note.topicId, title: res.note.title || "Untitled note", text: "", quote: null, tags: [], pinned: false,
      sourceKind: "loose", sourceId: null, anchor: null, sourceLabel: null, track: null,
      createdAt: res.note.createdAt, updatedAt: res.note.updatedAt,
    };
    setItems((prev) => [item, ...prev]);
    setQuery("");
    setFrom("all");
    setTrack("all");
    setFresh(item.key);
    await select(item);
  };

  const removeNote = async () => {
    if (!current || current.type !== "note") return;
    const gone: NotebookItem = { ...current, ...(draftRef.current ?? {}) };
    autosave.cancel();
    await api.deleteNote(gone.key);
    const rest = items.filter((i) => i.key !== gone.key);
    setItems(rest);
    await select(rest[0] ?? null);
    onDataChanged();
    toast(`Deleted "${gone.title || "Untitled note"}"`, {
      action: {
        label: "Undo",
        onClick: async () => {
          const res =
            gone.sourceKind === "topic"
              ? await api.saveNote(gone.key, { title: gone.title, contentMd: gone.text, tags: gone.tags, pinned: gone.pinned })
              : await api.createNote({ sourceKind: gone.sourceKind, sourceId: gone.sourceId, anchor: gone.anchor, quote: gone.quote, title: gone.title, contentMd: gone.text, tags: gone.tags });
          const back = { ...gone, key: res.note.topicId, updatedAt: res.note.updatedAt };
          setItems((prev) => [back, ...prev]);
          await select(back);
          onDataChanged();
        },
      },
    });
  };

  /** Where an item came from, as a short line, and how to go back there. */
  const origin = (i: NotebookItem): { label: string; open?: () => void; openLabel?: string } | null => {
    switch (i.sourceKind) {
      case "guide":
        return { label: i.sourceLabel ?? "Lesson", open: () => i.sourceId && onNavigate({ name: "guide", id: i.sourceId }), openLabel: "Open lesson" };
      case "problem":
        return { label: i.sourceLabel ?? "Problem", open: () => onNavigate({ name: "mistakes" }), openLabel: "Mistake journal" };
      case "day":
        return { label: i.sourceLabel ?? "Plan day", open: () => onNavigate({ name: "plan" }), openLabel: "Open plan" };
      case "topic": {
        if (isStory(i)) return { label: i.sourceLabel ?? "Story bank", open: () => onNavigate({ name: "stories" }), openLabel: "Open story bank" };
        const meta = i.sourceId ? topicMetaById[i.sourceId] : undefined;
        return {
          label: meta?.title ?? i.sourceId ?? "Lesson",
          open: meta?.ready && i.sourceId ? () => onOpenTopic(i.sourceId as string) : undefined,
          openLabel: meta?.kind === "case_study" ? "Open case study" : "Open lesson",
        };
      }
      default:
        return null;
    }
  };

  const filters = (
    <nav className="nb-filters" aria-label="Filter notes">
      <div className="nb-filter-group" role="group" aria-label="From">
        {FROM.map((f) =>
          f.id === "all" || counts[f.id] > 0 ? (
            <button key={f.id} type="button" className="nb-filter" aria-pressed={from === f.id} onClick={() => setFrom(f.id)}>
              <span>{f.label}</span>
              <span className="nb-filter-count">{counts[f.id]}</span>
            </button>
          ) : null,
        )}
      </div>
      <div className="nb-filter-group" role="group" aria-label="Track">
        {TRACKS.map((t) => (
          <button key={t.id} type="button" className="nb-filter" aria-pressed={track === t.id} onClick={() => setTrack(t.id)}>
            <span>{t.label}</span>
          </button>
        ))}
      </div>
    </nav>
  );

  const o = current ? origin(current) : null;
  const detail = !current ? (
    <div className="notes-empty">
      <h2>Your notes</h2>
      <p>Notes you take in a lesson, on a problem or at the end of a day gather here. You can also write one of your own.</p>
      <button type="button" className="btn-secondary" onClick={() => void createNote()}>
        <Plus size={14} aria-hidden /> Write a note
      </button>
    </div>
  ) : current.type === "highlight" ? (
    <section className="notes-doc nb-attempt nb-highlight" aria-label="Highlight">
      <div className="notes-doc-head">
        <h2 className="notes-title as-text">
          <Highlighter size={16} aria-hidden /> Highlight
        </h2>
      </div>
      <p className="nb-origin">
        {current.sourceLabel ?? "Lesson"}. {noteWhen(current.createdAt)}
        {current.cloze ? ", in Review as a card" : ""}
      </p>
      <blockquote className="hl-item-quote nb-hl-quote">{current.quote}</blockquote>
      {current.text && <p className="nb-attempt-text">{current.text}</p>}
      <div className="nb-hl-recall">
        <span className="hl-card-label">Recall it</span>
        <BlankedQuote quote={current.quote ?? ""} cloze={current.cloze ?? null} />
      </div>
      <div className="nb-attempt-actions">
        {current.sourceId && (
          <button type="button" className="btn-secondary" onClick={() => onNavigate({ name: "guide", id: current.sourceId as string })}>
            <ArrowUpRight size={14} aria-hidden /> Open lesson
          </button>
        )}
        {!current.cloze && (
          <span className="nb-origin">
            <Layers size={12} aria-hidden /> Make it a card from the lesson's Highlights list.
          </span>
        )}
      </div>
    </section>
  ) : current.type === "attempt" ? (
    <section className="notes-doc nb-attempt" aria-label="Attempt note">
      <div className="notes-doc-head">
        <h2 className="notes-title as-text">{current.title}</h2>
      </div>
      <p className="nb-origin">
        {noteWhen(current.createdAt)}, logged with an attempt{current.mistakeLabel ? `. ${current.mistakeLabel}` : ""}
      </p>
      {current.text ? <p className="nb-attempt-text">{current.text}</p> : <p className="nb-origin">No note with this attempt, only the mistake tag.</p>}
      <div className="nb-attempt-actions">
        <button type="button" className="btn-secondary" onClick={() => onNavigate({ name: "mistakes" })}>
          <ArrowUpRight size={14} aria-hidden /> Mistake journal
        </button>
        {current.sourceId && (
          <NotesSheetButton kind="problem" sourceId={current.sourceId} sourceTitle={current.title} label="Notes on this problem" className="btn-secondary" />
        )}
      </div>
    </section>
  ) : draft ? (
    <section className="notes-doc" aria-label="Note">
      <div className="notes-doc-head">
        <input id="vault-note-title" aria-label="Note title" className="notes-title" value={draft.title} placeholder="Untitled note" onChange={(e) => update({ title: e.target.value })} />
        <div className="notes-actions">
          <span className="notes-status" data-status={autosave.status} role="status" aria-live="polite">
            {saveStatusText(autosave.status)}
            {autosave.status === "error" && (
              <button type="button" className="notes-retry" onClick={() => void autosave.flush().catch(() => toast.error("Still couldn't save. Check your connection."))}>
                Retry
              </button>
            )}
          </span>
          <button type="button" className="icon-btn" aria-label={draft.pinned ? "Unpin note" : "Pin note"} aria-pressed={draft.pinned} title={draft.pinned ? "Unpin" : "Pin to the top"} onClick={() => update({ pinned: !draft.pinned }, true)}>
            <Pin size={14} />
          </button>
          <button type="button" className="icon-btn" aria-label="Download as Markdown" title="Download as Markdown" onClick={() => downloadMarkdown(draft.title, draft.key, draft.text)}>
            <Download size={14} />
          </button>
          <button type="button" className="icon-btn danger" aria-label="Delete note" title="Delete note" onClick={() => void removeNote()}>
            <Trash2 size={14} />
          </button>
        </div>
      </div>
      {o && (
        <p className="nb-origin">
          {kindWord(current)}: {o.label}
          {o.open && (
            <button type="button" className="link-btn nb-open" onClick={o.open}>
              <Compass size={13} aria-hidden /> {o.openLabel}
            </button>
          )}
        </p>
      )}
      {current.quote && <blockquote className="src-note-quote nb-quote">{current.quote}</blockquote>}
      <TagInput id="vault-note-tags" tags={draft.tags} suggestions={allTags} onChange={(tags) => update({ tags }, true)} />
      <Suspense fallback={<div className="notes-loading">Opening editor…</div>}>
        <NoteEditor docKey={draft.key} autoFocus={fresh === draft.key} value={draft.text} onChange={(text) => update({ text })} ariaLabel="Note text" />
      </Suspense>
    </section>
  ) : null;

  return (
    <div className="notes-page">
      <div className="notes-shell nb-shell">
        <aside className="nb-side">
          <h1 className="page-title">Notes</h1>
          <div className="notes-list-head">
            <label className="notes-search">
              <Search size={14} aria-hidden />
              <input id="notes-vault-search" aria-label="Search notes" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search notes" />
            </label>
          </div>
          {filters}
        </aside>
        <div className="notes-list nb-list" aria-label="Notes">
          <div className="notes-list-head">
            <h2 className="notes-count">{FROM.find((f) => f.id === from)?.label}</h2>
            <button type="button" className="btn-primary" onClick={() => void createNote()}>
              <Plus size={14} aria-hidden /> New note
            </button>
          </div>
          <div className="notes-items">
            {loaded && shown.length === 0 && (
              <p className="notes-empty-line">
                {searched
                  ? `Nothing matches "${query.trim()}".`
                  : items.length === 0
                    ? "No notes yet. Select text in a lesson and press Note this, or write one here."
                    : "Nothing here with these filters."}
              </p>
            )}
            {groups.map((g) => (
              <section key={g.label} className="nb-group" aria-label={g.label}>
                <h3 className="nb-group-head">{g.label}</h3>
                {g.list.map((i) => {
                  const preview = notePreview(i.text, 140);
                  return (
                    <button key={i.key} type="button" className="notes-item" data-type={i.type} aria-current={selected === i.key} onClick={() => void select(i)}>
                      <span className="notes-item-title">
                        <span>{highlight(i.title || "Untitled note", searched ?? [])}</span>
                        {i.pinned && <Pin size={12} aria-label="Pinned" />}
                      </span>
                      {i.quote && <span className="notes-item-quote">{highlight(notePreview(i.quote, 90), searched ?? [])}</span>}
                      {preview ? (
                        <span className="notes-item-preview">{highlight(preview, searched ?? [])}</span>
                      ) : !i.quote ? (
                        <span className="notes-item-preview empty">{i.type === "attempt" ? i.mistakeLabel ?? "Attempt" : "Empty"}</span>
                      ) : null}
                      <span className="notes-item-meta">
                        {noteWhen(i.updatedAt)}, {i.type === "attempt"
                          ? `attempt${i.mistakeLabel ? `: ${i.mistakeLabel}` : ""}`
                          : i.type === "highlight"
                            ? `highlight${i.cloze ? ", in Review" : ""}`
                            : kindWord(i).toLowerCase()}
                      </span>
                    </button>
                  );
                })}
              </section>
            ))}
          </div>
        </div>
        {detail}
      </div>
    </div>
  );
};
