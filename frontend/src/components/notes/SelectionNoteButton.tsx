import React, { useEffect, useState } from "react";
import { NotebookPen } from "lucide-react";

interface Picked {
  quote: string;
  anchor: string | undefined;
  top: number;
  left: number;
}

const MAX_QUOTE = 500;

/** The id of the last section heading (id "sec-…") before the node: the section the picked text sits in. */
function sectionOf(root: HTMLElement, node: Node): string | undefined {
  let found: string | undefined;
  root.querySelectorAll<HTMLElement>("[id^=\"sec-\"]").forEach((h) => {
    if (h.compareDocumentPosition(node) & Node.DOCUMENT_POSITION_FOLLOWING) found = h.id;
  });
  return found;
}

/**
 * Select text inside `root` and a small "Note this" button appears above it.
 * Works with mouse, touch and keyboard selection.
 */
export const SelectionNoteButton: React.FC<{
  root: React.RefObject<HTMLElement | null>;
  onNote: (quote: string, anchor: string | undefined) => void;
}> = ({ root, onNote }) => {
  const [picked, setPicked] = useState<Picked | null>(null);

  useEffect(() => {
    let frame = 0;
    const read = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const el = root.current;
        const sel = window.getSelection();
        if (!el || !sel || sel.isCollapsed || sel.rangeCount === 0) return setPicked(null);
        const range = sel.getRangeAt(0);
        if (!el.contains(range.commonAncestorContainer)) return setPicked(null);
        const quote = sel.toString().replace(/\s+/g, " ").trim();
        if (quote.length < 2) return setPicked(null);
        const rect = range.getBoundingClientRect();
        if (!rect.width && !rect.height) return setPicked(null);
        setPicked({
          quote: quote.length > MAX_QUOTE ? `${quote.slice(0, MAX_QUOTE - 1)}…` : quote,
          anchor: sectionOf(el, range.startContainer),
          top: Math.max(8, rect.top - 46),
          left: Math.min(Math.max(8, rect.left + rect.width / 2 - 60), window.innerWidth - 140),
        });
      });
    };
    const hide = () => setPicked(null);
    document.addEventListener("selectionchange", read);
    // The button is placed in the viewport, so any scroll moves it away from its text: hide it.
    window.addEventListener("scroll", hide, true);
    window.addEventListener("resize", hide);
    return () => {
      cancelAnimationFrame(frame);
      document.removeEventListener("selectionchange", read);
      window.removeEventListener("scroll", hide, true);
      window.removeEventListener("resize", hide);
    };
  }, [root]);

  if (!picked) return null;
  return (
    <div className="sel-note" style={{ top: picked.top, left: picked.left }} role="toolbar" aria-label="Selected text">
      <button
        type="button"
        className="sel-note-btn"
        // Keep the selection while pressing the button.
        onMouseDown={(e) => e.preventDefault()}
        onClick={() => {
          onNote(picked.quote, picked.anchor);
          window.getSelection()?.removeAllRanges();
          setPicked(null);
        }}
      >
        <NotebookPen size={14} aria-hidden /> Note this
      </button>
    </div>
  );
};
