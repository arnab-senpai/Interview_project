import React, { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Check, Pencil, Plus, Trash2 } from "lucide-react";
import { api, type NoteSourceKind, type StudyNote } from "../../api/client";
import { renderMarkdown } from "../../utils/markdown";
import { noteWhen } from "./notePreview";
import { saveStatusText, useAutosave } from "./useAutosave";

const NoteEditor = lazy(() => import("./NoteEditor"));

/** Ask the panel to start a note, for example from text picked in the guide. Change nonce to ask again. */
export interface NoteRequest {
  nonce: number;
  quote?: string;
  anchor?: string;
  /** Open this note instead of starting one. */
  open?: string;
}

interface Props {
  kind: Exclude<NoteSourceKind, "loose" | "topic">;
  sourceId: string;
  /** Used as the note's title, with the section name when there is one. */
  sourceTitle: string;
  /** Section heading id to name, for guide notes. */
  sectionName?: (anchor: string) => string | undefined;
  request?: NoteRequest | null;
  /** Called once a request has been taken up, so a remounted panel does not start the same note twice. */
  onRequestHandled?: () => void;
  onJump?: (anchor: string) => void;
  onNotesChange?: (notes: StudyNote[]) => void;
  emptyHint?: string;
  /** Start a note at once when there are none, for places where writing is the point (a problem, a day). */
  startOpen?: boolean;
}

interface Editing {
  key: string | null;
  quote: string | null;
  anchor: string | null;
  contentMd: string;
  /** Changes when a different note is opened, so the editor reloads. */
  doc: string;
}

/** The notes on one guide, problem or plan day: cards you can open and edit in place, and a new-note box. */
export const SourceNotes: React.FC<Props> = ({ kind, sourceId, sourceTitle, sectionName, request, onRequestHandled, onJump, onNotesChange, emptyHint, startOpen }) => {
  const [notes, setNotes] = useState<StudyNote[] | null>(null);
  const [editing, setEditing] = useState<Editing | null>(null);
  const editingRef = useRef<Editing | null>(null);
  editingRef.current = editing;
  const onChangeRef = useRef(onNotesChange);
  onChangeRef.current = onNotesChange;

  const publish = (next: StudyNote[]) => {
    setNotes(next);
    onChangeRef.current?.(next);
  };
  const notesRef = useRef<StudyNote[]>([]);
  notesRef.current = notes ?? [];

  const titleFor = useCallback(
    (anchor: string | null) => {
      const sec = anchor ? sectionName?.(anchor) : undefined;
      return sec ? `${sourceTitle} · ${sec}` : sourceTitle;
    },
    [sectionName, sourceTitle],
  );

  // The key a new note got from the server, by editor doc, so a save queued before the create returned updates it.
  const createdKeys = useRef(new Map<string, string>());
  const save = useCallback(
    async (e: Editing) => {
      let note: StudyNote;
      const key = e.key ?? createdKeys.current.get(e.doc) ?? null;
      if (!key) {
        note = (await api.createNote({ sourceKind: kind, sourceId, anchor: e.anchor, quote: e.quote, title: titleFor(e.anchor), contentMd: e.contentMd })).note;
        createdKeys.current.set(e.doc, note.topicId);
        // Later saves of this note go to its new key.
        if (editingRef.current && editingRef.current.doc === e.doc) {
          editingRef.current = { ...editingRef.current, key: note.topicId };
          setEditing(editingRef.current);
        }
      } else {
        const prev = notesRef.current.find((n) => n.topicId === key);
        note = (await api.saveNote(key, { title: prev?.title || titleFor(e.anchor), contentMd: e.contentMd, tags: prev?.tags ?? [], pinned: prev?.pinned ?? false })).note;
      }
      const rest = notesRef.current.filter((n) => n.topicId !== note.topicId);
      publish([note, ...rest]);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [kind, sourceId, titleFor],
  );
  const autosave = useAutosave(save);

  useEffect(() => {
    let cancelled = false;
    setNotes(null);
    setEditing(null);
    api.listNotes({ sourceKind: kind, sourceId }).then(
      (r) => {
        if (cancelled) return;
        publish(r.notes);
        if (startOpen && r.notes.length === 0) setEditing({ key: null, quote: null, anchor: null, contentMd: "", doc: `new-${Date.now()}` });
      },
      () => !cancelled && publish([]),
    );
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kind, sourceId]);

  /** Close the open note: save it, and drop it if it ended up with nothing in it. */
  const finish = useCallback(async () => {
    const cur = editingRef.current;
    await autosave.flush().catch(() => undefined);
    setEditing(null);
    const key = cur ? cur.key ?? createdKeys.current.get(cur.doc) : undefined;
    if (cur && key && !cur.contentMd.trim() && !cur.quote) {
      await api.deleteNote(key).catch(() => undefined);
      publish(notesRef.current.filter((n) => n.topicId !== key));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autosave]);

  const start = useCallback(
    async (quote?: string, anchor?: string) => {
      await finish();
      const fresh: Editing = { key: null, quote: quote?.trim() || null, anchor: anchor || null, contentMd: "", doc: `new-${Date.now()}` };
      editingRef.current = fresh;
      setEditing(fresh);
      // A highlight is worth keeping on its own, so save it at once.
      if (fresh.quote) autosave.schedule(fresh);
    },
    [finish, autosave],
  );

  const open = useCallback(
    async (n: StudyNote) => {
      await finish();
      setEditing({ key: n.topicId, quote: n.quote, anchor: n.anchor, contentMd: n.contentMd, doc: n.topicId });
    },
    [finish],
  );

  const lastNonce = useRef<number | null>(null);
  useEffect(() => {
    if (!request || request.nonce === lastNonce.current || notes === null) return;
    lastNonce.current = request.nonce;
    const asked = request.open ? notes.find((n) => n.topicId === request.open) : undefined;
    if (asked) void open(asked);
    else void start(request.quote, request.anchor);
    onRequestHandled?.();
  }, [request, notes, start, open, onRequestHandled]);

  const remove = async (n: StudyNote) => {
    const cur = editingRef.current;
    if (cur && (cur.key ?? createdKeys.current.get(cur.doc)) === n.topicId) {
      autosave.cancel();
      setEditing(null);
    }
    await api.deleteNote(n.topicId);
    publish(notesRef.current.filter((x) => x.topicId !== n.topicId));
    toast("Note deleted", {
      action: {
        label: "Undo",
        onClick: async () => {
          const res = await api.createNote({ sourceKind: kind, sourceId, anchor: n.anchor, quote: n.quote, title: n.title, contentMd: n.contentMd, tags: n.tags });
          publish([res.note, ...notesRef.current]);
        },
      },
    });
  };

  const change = (contentMd: string) => {
    const cur = editingRef.current;
    if (!cur) return;
    const next = { ...cur, contentMd };
    editingRef.current = next;
    setEditing(next);
    autosave.schedule(next);
  };

  const sectionChip = (anchor: string | null) => {
    const name = anchor ? sectionName?.(anchor) : undefined;
    if (!anchor || !name) return null;
    return onJump ? (
      <button type="button" className="src-note-section" onClick={() => onJump(anchor)} title="Go to this section">
        {name}
      </button>
    ) : (
      <span className="src-note-section">{name}</span>
    );
  };

  const editingKey = editing ? editing.key ?? createdKeys.current.get(editing.doc) : undefined;
  const shown = (notes ?? []).filter((n) => n.topicId !== editingKey);

  return (
    <div className="src-notes">
      <div className="src-notes-head">
        <span>{notes === null ? "Your notes" : notes.length === 1 ? "1 note" : `${notes.length} notes`}</span>
        {!editing && (
          <button type="button" className="btn-secondary" onClick={() => void start()}>
            <Plus size={13} aria-hidden /> New note
          </button>
        )}
      </div>

      {editing && (
        <div className="src-note editing">
          {editing.quote && <blockquote className="src-note-quote">{editing.quote}</blockquote>}
          {sectionChip(editing.anchor)}
          <Suspense fallback={<div className="notes-loading">Opening editor…</div>}>
            <NoteEditor
              docKey={editing.doc}
              value={editing.contentMd}
              onChange={change}
              autoFocus
              compact
              placeholder={editing.quote ? "Why does this matter? Type / for a template" : "Write a note, or type / for a template"}
              ariaLabel={`Note on ${sourceTitle}`}
            />
          </Suspense>
          <div className="src-note-foot">
            <span className="notes-status" data-status={autosave.status} role="status" aria-live="polite">
              {saveStatusText(autosave.status)}
            </span>
            <span className="src-note-actions">
              {editingKey && (
                <button
                  type="button"
                  className="icon-btn danger"
                  aria-label="Delete note"
                  onClick={() => {
                    const n = notesRef.current.find((x) => x.topicId === editingKey);
                    if (n) void remove({ ...n, contentMd: editing.contentMd });
                  }}
                >
                  <Trash2 size={14} />
                </button>
              )}
              <button type="button" className="btn-primary" onClick={() => void finish()}>
                <Check size={13} aria-hidden /> Done
              </button>
            </span>
          </div>
        </div>
      )}

      {notes !== null && notes.length === 0 && !editing && (
        <p className="src-notes-empty">{emptyHint ?? "No notes here yet."}</p>
      )}

      {shown.map((n) => (
        <article key={n.topicId} className="src-note">
          {n.quote && <blockquote className="src-note-quote">{n.quote}</blockquote>}
          {n.contentMd.trim() && <div className="src-note-body">{renderMarkdown(n.contentMd)}</div>}
          <div className="src-note-meta">
            {sectionChip(n.anchor)}
            <span>{noteWhen(n.updatedAt)}</span>
            <span className="src-note-actions">
              <button type="button" className="icon-btn" aria-label="Edit note" onClick={() => void open(n)}>
                <Pencil size={13} />
              </button>
              <button type="button" className="icon-btn danger" aria-label="Delete note" onClick={() => void remove(n)}>
                <Trash2 size={13} />
              </button>
            </span>
          </div>
        </article>
      ))}
    </div>
  );
};
