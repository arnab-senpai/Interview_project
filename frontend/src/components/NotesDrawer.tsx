import React, { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Pin, Quote, X } from "lucide-react";
import { api } from "../api/client";
import { TagInput } from "./notes/TagInput";
import type { NoteEditorHandle } from "./notes/NoteEditor";
import { saveStatusText, useAutosave } from "./notes/useAutosave";

const NoteEditor = lazy(() => import("./notes/NoteEditor"));

interface NotesDrawerProps {
  open: boolean;
  topicId: string;
  topicTitle: string;
  activeStepQuote?: string | null;
  onClose: () => void;
  onNoteSaved?: () => void;
}

interface Draft {
  title: string;
  contentMd: string;
  tags: string[];
  pinned: boolean;
}

/** A note for the topic on screen, in a side drawer. Saves as you type; closing saves anything pending. */
export const NotesDrawer: React.FC<NotesDrawerProps> = ({ open, topicId, topicTitle, activeStepQuote, onClose, onNoteSaved }) => {
  const [draft, setDraft] = useState<Draft | null>(null);
  const draftRef = useRef<Draft | null>(null);
  draftRef.current = draft;
  const editorHandle = useRef<NoteEditorHandle | null>(null);
  const onSavedRef = useRef(onNoteSaved);
  onSavedRef.current = onNoteSaved;

  const save = useCallback(
    async (d: Draft) => {
      await api.saveNote(topicId, { title: d.title.trim() || topicTitle, contentMd: d.contentMd, tags: d.tags, pinned: d.pinned });
      onSavedRef.current?.();
    },
    [topicId, topicTitle],
  );
  const autosave = useAutosave(save);

  useEffect(() => {
    if (!open || !topicId) return;
    let cancelled = false;
    setDraft(null);
    api
      .getNote(topicId)
      .then((res) => {
        if (cancelled) return;
        setDraft({
          title: res.exists ? res.note.title : topicTitle,
          contentMd: res.note.contentMd,
          tags: res.note.tags ?? [],
          pinned: Boolean(res.note.pinned),
        });
      })
      .catch(() => {
        if (!cancelled) setDraft({ title: topicTitle, contentMd: "", tags: [], pinned: false });
      });
    return () => {
      cancelled = true;
    };
  }, [open, topicId, topicTitle]);

  const update = (patch: Partial<Draft>, now = false) => {
    const cur = draftRef.current;
    if (!cur) return;
    const next = { ...cur, ...patch };
    draftRef.current = next;
    setDraft(next);
    autosave.schedule(next);
    if (now) void autosave.flush().catch(() => undefined);
  };

  const close = () => {
    void autosave.flush().catch(() => undefined);
    onClose();
  };

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="notes-drawer-scrim"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.16 }}
          onClick={close}
        >
          <motion.div
            className="notes-drawer"
            role="dialog"
            aria-label={`Notes on ${topicTitle}`}
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 360, damping: 34 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="notes-drawer-head">
              <div className="notes-drawer-titles">
                <span className="notes-drawer-kicker">Notes on {topicTitle}</span>
                <input
                  id="drawer-note-title"
                  aria-label="Note title"
                  className="notes-title"
                  value={draft?.title ?? ""}
                  placeholder={topicTitle}
                  disabled={!draft}
                  onChange={(e) => update({ title: e.target.value })}
                />
              </div>
              <div className="notes-actions">
                <span className="notes-status" data-status={autosave.status} role="status" aria-live="polite">
                  {saveStatusText(autosave.status)}
                </span>
                <button
                  type="button"
                  className="icon-btn"
                  aria-label={draft?.pinned ? "Unpin note" : "Pin note"}
                  aria-pressed={Boolean(draft?.pinned)}
                  title="Pin to the top of Notes"
                  disabled={!draft}
                  onClick={() => update({ pinned: !draft?.pinned }, true)}
                >
                  <Pin size={14} />
                </button>
                <button type="button" className="icon-btn" aria-label="Close notes" onClick={close}>
                  <X size={15} />
                </button>
              </div>
            </div>

            {!draft ? (
              <div className="notes-loading">Opening your note…</div>
            ) : (
              <div className="notes-drawer-body">
                <div className="notes-drawer-row">
                  <TagInput id="drawer-note-tags" tags={draft.tags} onChange={(tags) => update({ tags }, true)} />
                  {activeStepQuote && (
                    <button type="button" className="btn-secondary" onClick={() => editorHandle.current?.append(activeStepQuote)}>
                      <Quote size={13} aria-hidden /> Quote this step
                    </button>
                  )}
                </div>
                <Suspense fallback={<div className="notes-loading">Opening editor…</div>}>
                  <NoteEditor
                    docKey={topicId}
                    value={draft.contentMd}
                    onChange={(contentMd) => update({ contentMd })}
                    handleRef={editorHandle}
                    autoFocus
                    compact
                    ariaLabel={`Note on ${topicTitle}`}
                  />
                </Suspense>
              </div>
            )}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};
