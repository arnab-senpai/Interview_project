import React, { useEffect, useState } from "react";
import { Highlighter, Layers, NotebookPen } from "lucide-react";

interface Picked {
  range: Range;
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
 * Select text inside `root` and a small bar appears above it: Highlight, Note this, and Card
 * (a highlight made into a review card). Works with mouse, touch and keyboard selection.
 */
export const SelectionNoteButton: React.FC<{
  root: React.RefObject<HTMLElement | null>;
  onNote: (quote: string, anchor: string | undefined) => void;
  onHighlight?: (range: Range, anchor: string | undefined) => void;
  onCard?: (range: Range, anchor: string | undefined) => void;
}> = ({ root, onNote, onHighlight, onCard }) => {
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
          range: range.cloneRange(),
          quote: quote.length > MAX_QUOTE ? `${quote.slice(0, MAX_QUOTE - 1)}…` : quote,
          anchor: sectionOf(el, range.startContainer),
          top: Math.max(8, rect.top - 46),
          left: Math.min(Math.max(8, rect.left + rect.width / 2 - (onHighlight ? 140 : 60)), window.innerWidth - (onHighlight ? 300 : 140)),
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
  }, [root, onHighlight]);

  if (!picked) return null;
  const act = (fn: (range: Range, anchor: string | undefined) => void) => () => {
    fn(picked.range, picked.anchor);
    window.getSelection()?.removeAllRanges();
    setPicked(null);
  };
  return (
    <div className="sel-note" style={{ top: picked.top, left: picked.left }} role="toolbar" aria-label="Selected text">
      {onHighlight && (
        <button type="button" className="sel-note-btn" data-kind="highlight" onMouseDown={(e) => e.preventDefault()} onClick={act(onHighlight)}>
          <Highlighter size={14} aria-hidden /> Highlight
        </button>
      )}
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
      {onCard && (
        <button
          type="button"
          className="sel-note-btn"
          title="Highlight it and make a fill-in-the-blank review card"
          onMouseDown={(e) => e.preventDefault()}
          onClick={act(onCard)}
        >
          <Layers size={14} aria-hidden /> Card
        </button>
      )}
    </div>
  );
};
