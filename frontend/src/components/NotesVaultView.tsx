import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { Compass, Download, Pin, Plus, Search, Trash2 } from "lucide-react";
import { api, type StudyNote } from "../api/client";
import { TagInput } from "./notes/TagInput";
import { notePreview, noteWhen } from "./notes/notePreview";
import { saveStatusText, useAutosave } from "./notes/useAutosave";

const NoteEditor = lazy(() => import("./notes/NoteEditor"));

interface NotesVaultViewProps {
  topicMetaById: Record<string, { title: string; ready: boolean; kind: "lesson" | "case_study" }>;
  onOpenTopic: (topicId: string) => void;
  onDataChanged: () => void;
}

type Draft = Pick<StudyNote, "topicId" | "title" | "contentMd" | "tags" | "pinned">;

const toDraft = (n: StudyNote): Draft => ({ topicId: n.topicId, title: n.title, contentMd: n.contentMd, tags: n.tags, pinned: n.pinned });

function downloadMarkdown(d: Draft) {
  const blob = new Blob([`# ${d.title}\n\n${d.contentMd}`], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${d.topicId}.md`;
  a.click();
  URL.revokeObjectURL(url);
}

export const NotesVaultView: React.FC<NotesVaultViewProps> = ({ topicMetaById, onOpenTopic, onDataChanged }) => {
  const [notes, setNotes] = useState<StudyNote[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [query, setQuery] = useState("");
  const [pinnedOnly, setPinnedOnly] = useState(false);
  const onDataChangedRef = useRef(onDataChanged);
  onDataChangedRef.current = onDataChanged;

  const save = useCallback(async (d: Draft) => {
    const res = await api.saveNote(d.topicId, { title: d.title.trim() || "Untitled note", contentMd: d.contentMd, tags: d.tags, pinned: d.pinned });
    setNotes((prev) => prev.map((n) => (n.topicId === d.topicId ? res.note : n)));
    onDataChangedRef.current();
  }, []);
  const autosave = useAutosave(save);

  const draftRef = useRef<Draft | null>(null);
  draftRef.current = draft;
  const update = (patch: Partial<Draft>, now = false) => {
    const cur = draftRef.current;
    if (!cur) return;
    const next = { ...cur, ...patch };
    draftRef.current = next;
    setDraft(next);
    // Show the change in the list at once; the server copy follows.
    setNotes((prev) => prev.map((n) => (n.topicId === next.topicId ? { ...n, ...patch } : n)));
    autosave.schedule(next);
    if (now) void autosave.flush().catch(() => undefined);
  };

  const open = async (n: StudyNote | null) => {
    await autosave.flush().catch(() => undefined);
    setDraft(n ? toDraft(n) : null);
  };

  useEffect(() => {
    api
      .listNotes()
      .then((res) => {
        setNotes(res.notes);
        setDraft(res.notes[0] ? toDraft(res.notes[0]) : null);
      })
      .catch(() => toast.error("Couldn't load your notes."))
      .finally(() => setLoaded(true));
  }, []);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return notes.filter((n) => {
      if (pinnedOnly && !n.pinned) return false;
      if (!q) return true;
      return (
        n.title.toLowerCase().includes(q) ||
        n.contentMd.toLowerCase().includes(q) ||
        (topicMetaById[n.topicId]?.title ?? "").toLowerCase().includes(q) ||
        n.tags.some((t) => t.toLowerCase().includes(q))
      );
    });
  }, [notes, query, pinnedOnly, topicMetaById]);

  const allTags = useMemo(() => [...new Set(notes.flatMap((n) => n.tags))].sort(), [notes]);

  const createNote = async () => {
    await autosave.flush().catch(() => undefined);
    // A blank note: nothing pre-filled, and an empty save does not count toward the streak.
    const res = await api.saveNote(`scratch-${Date.now()}`, { title: "Untitled note", contentMd: "", tags: [], pinned: false });
    setNotes((prev) => [res.note, ...prev]);
    setDraft(toDraft(res.note));
    setQuery("");
    setPinnedOnly(false);
  };

  const removeNote = async () => {
    if (!draft) return;
    const gone = draft;
    autosave.cancel();
    await api.deleteNote(gone.topicId);
    const rest = notes.filter((n) => n.topicId !== gone.topicId);
    setNotes(rest);
    setDraft(rest[0] ? toDraft(rest[0]) : null);
    onDataChanged();
    toast(`Deleted "${gone.title || "Untitled note"}"`, {
      action: {
        label: "Undo",
        onClick: async () => {
          const res = await api.saveNote(gone.topicId, { title: gone.title, contentMd: gone.contentMd, tags: gone.tags, pinned: gone.pinned });
          setNotes((prev) => [res.note, ...prev.filter((n) => n.topicId !== gone.topicId)]);
          setDraft(toDraft(res.note));
          onDataChanged();
        },
      },
    });
  };

  const KIND_LABEL: Partial<Record<StudyNote["sourceKind"], string>> = { guide: "Guide", problem: "Problem", day: "Plan day" };
  const source = (n: StudyNote) =>
    n.sourceKind === "topic" ? topicMetaById[n.topicId]?.title ?? n.topicId : KIND_LABEL[n.sourceKind] ?? null;
  const linked = draft ? topicMetaById[draft.topicId] : undefined;

  return (
    <div className="notes-page">
      <div className="notes-shell card">
        <aside className="notes-list" aria-label="Your notes">
          <div className="notes-list-head">
            <span className="notes-count">{notes.length === 1 ? "1 note" : `${notes.length} notes`}</span>
            <button type="button" className="btn-primary" onClick={() => void createNote()}>
              <Plus size={14} aria-hidden /> New note
            </button>
          </div>
          <div className="notes-filter">
            <label className="notes-search">
              <Search size={14} aria-hidden />
              <input
                id="notes-vault-search"
                aria-label="Search notes"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search notes and tags"
              />
            </label>
            <div className="notes-scope" role="group" aria-label="Show">
              <button type="button" className="chip-btn" data-active={!pinnedOnly} onClick={() => setPinnedOnly(false)}>All</button>
              <button type="button" className="chip-btn" data-active={pinnedOnly} onClick={() => setPinnedOnly(true)}>Pinned</button>
            </div>
          </div>
          <div className="notes-items">
            {loaded && filtered.length === 0 && (
              <p className="notes-empty-line">
                {notes.length === 0 ? "No notes yet." : "No notes match."}
              </p>
            )}
            {filtered.map((n) => {
              const from = source(n);
              const preview = notePreview(n.contentMd, 120);
              return (
                <button
                  key={n.topicId}
                  type="button"
                  className="notes-item"
                  aria-current={draft?.topicId === n.topicId}
                  onClick={() => void open(n)}
                >
                  <span className="notes-item-title">
                    {n.title || "Untitled note"}
                    {n.pinned && <Pin size={12} aria-label="Pinned" />}
                  </span>
                  {preview ? <span className="notes-item-preview">{preview}</span> : <span className="notes-item-preview empty">Empty</span>}
                  <span className="notes-item-meta">
                    {noteWhen(n.updatedAt)}
                    {from ? ` · ${from}` : ""}
                  </span>
                </button>
              );
            })}
          </div>
        </aside>

        {!draft ? (
          <div className="notes-empty">
            <h2>Your notes</h2>
            <p>Write down what clicked, the bug you made, or a question to ask yourself later. Notes save as you type.</p>
            <button type="button" className="btn-primary" onClick={() => void createNote()}>
              <Plus size={14} aria-hidden /> Write a note
            </button>
          </div>
        ) : (
          <section className="notes-doc" aria-label="Note">
            <div className="notes-doc-head">
              <input
                id="vault-note-title"
                aria-label="Note title"
                className="notes-title"
                value={draft.title}
                placeholder="Untitled note"
                onChange={(e) => update({ title: e.target.value })}
              />
              <div className="notes-actions">
                <span className="notes-status" data-status={autosave.status} role="status" aria-live="polite">
                  {saveStatusText(autosave.status)}
                  {autosave.status === "error" && (
                    <button type="button" className="notes-retry" onClick={() => void autosave.flush().catch(() => toast.error("Still couldn't save. Check your connection."))}>
                      Retry
                    </button>
                  )}
                </span>
                {linked?.ready && (
                  <button type="button" className="btn-secondary" onClick={() => onOpenTopic(draft.topicId)}>
                    <Compass size={14} aria-hidden /> Open {linked.kind === "lesson" ? "lesson" : "case study"}
                  </button>
                )}
                <button type="button" className="icon-btn" aria-label={draft.pinned ? "Unpin note" : "Pin note"} aria-pressed={draft.pinned} title={draft.pinned ? "Unpin" : "Pin to the top"} onClick={() => update({ pinned: !draft.pinned }, true)}>
                  <Pin size={14} />
                </button>
                <button type="button" className="icon-btn" aria-label="Download as Markdown" title="Download as Markdown" onClick={() => downloadMarkdown(draft)}>
                  <Download size={14} />
                </button>
                <button type="button" className="icon-btn danger" aria-label="Delete note" title="Delete note" onClick={() => void removeNote()}>
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
            <TagInput id="vault-note-tags" tags={draft.tags} suggestions={allTags} onChange={(tags) => update({ tags }, true)} />
            <Suspense fallback={<div className="notes-loading">Opening editor…</div>}>
              <NoteEditor docKey={draft.topicId} value={draft.contentMd} onChange={(contentMd) => update({ contentMd })} ariaLabel="Note text" />
            </Suspense>
          </section>
        )}
      </div>
    </div>
  );
};
