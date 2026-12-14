import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { toast } from "sonner";
import { Eye, EyeOff, Highlighter, Layers, NotebookPen, Trash2, X } from "lucide-react";
import { api, type Highlight } from "../../api/client";
import {
  blankOut,
  locate,
  selectorAt,
  selectorFrom,
  suggestCloze,
  textIndex,
  toRange,
  type TextIndex,
} from "./highlightAnchor";

/** The anchor of a line kept from an outside original rather than marked on the page. */
export const PASSAGE_ANCHOR = "original";

/** Highlights per section past which the reader is nudged to mark less. */
export const SOFT_CAP = 3;

interface Placed {
  start: number;
  end: number;
  range: Range;
}

type HighlightRegistry = { set: (name: string, h: unknown) => void; delete: (name: string) => void };
const registry = (): HighlightRegistry | null => {
  const reg = (globalThis.CSS as unknown as { highlights?: HighlightRegistry } | undefined)?.highlights;
  return reg && typeof (globalThis as { Highlight?: unknown }).Highlight === "function" ? reg : null;
};
const makePaint = (ranges: Range[]) => new (globalThis as unknown as { Highlight: new (...r: Range[]) => unknown }).Highlight(...ranges);

/** The id of the last section heading (id "sec-…") at or before the node. */
export function sectionOf(root: HTMLElement, node: Node): string | undefined {
  let found: string | undefined;
  root.querySelectorAll<HTMLElement>('[id^="sec-"]').forEach((h) => {
    if (h === node || h.compareDocumentPosition(node) & Node.DOCUMENT_POSITION_FOLLOWING) found = h.id;
  });
  return found;
}

export interface GuideHighlightsApi {
  list: Highlight[];
  placed: Map<string, Placed>;
  /** Highlights in reading order, then the ones that could not be placed. */
  ordered: Highlight[];
  create: (range: Range, anchor: string | undefined) => Promise<Highlight | null>;
  /** Keep a line typed or pasted from outside the page (an Engineer's shelf original). It is never painted. */
  addPassage: (quote: string) => Promise<Highlight | null>;
  remove: (id: string) => Promise<void>;
  saveCard: (id: string, cloze: string, note: string) => Promise<void>;
  removeCard: (id: string) => Promise<void>;
  focus: (id: string) => void;
  clicked: { id: string; top: number; left: number } | null;
  closeClicked: () => void;
  painted: boolean;
}

/**
 * A guide's highlights: loads them, paints them over the text with the CSS Custom Highlight API (so React's
 * DOM is never touched), finds them again when the guide changes, and notices a click on one.
 * `bodyKey` changes whenever the text on screen changes (another layer, another guide).
 */
export function useGuideHighlights(guideId: string, bodyRef: React.RefObject<HTMLElement | null>, bodyKey: string): GuideHighlightsApi {
  const [list, setList] = useState<Highlight[]>([]);
  const [placed, setPlaced] = useState<Map<string, Placed>>(new Map());
  const [clicked, setClicked] = useState<GuideHighlightsApi["clicked"]>(null);
  const [focusId, setFocusId] = useState<string | null>(null);
  const indexRef = useRef<TextIndex | null>(null);
  const healed = useRef(new Set<string>());

  useEffect(() => {
    setList([]);
    setPlaced(new Map());
    healed.current = new Set();
    api.listHighlights(guideId).then(
      (r) => setList(r.highlights),
      () => undefined,
    );
  }, [guideId]);

  // Find every highlight in the text on screen. Code blocks and scenes load later, so look again when the text changes.
  useEffect(() => {
    const root = bodyRef.current;
    if (!root) return;
    let timer = 0;
    const run = () => {
      const index = textIndex(root);
      indexRef.current = index;
      const next = new Map<string, Placed>();
      for (const h of list) {
        if (h.anchor === PASSAGE_ANCHOR) continue;
        const at = locate(index, h);
        if (!at) continue;
        const range = toRange(index, at.start, at.end);
        if (!range) continue;
        next.set(h.id, { start: at.start, end: at.end, range });
        // Found only roughly (the guide was edited): store where it is now, once.
        if (!at.exact && !healed.current.has(h.id)) {
          healed.current.add(h.id);
          const sel = selectorAt(index, at.start, at.end);
          const anchor = sectionOf(root, range.startContainer) ?? h.anchor;
          api.updateHighlight(h.id, { ...sel, anchor }).then(
            (r) => setList((l) => l.map((x) => (x.id === h.id ? r.highlight : x))),
            () => undefined,
          );
        }
      }
      setPlaced(next);
    };
    run();
    const obs = new MutationObserver(() => {
      window.clearTimeout(timer);
      timer = window.setTimeout(run, 200);
    });
    obs.observe(root, { childList: true, subtree: true, characterData: true });
    return () => {
      obs.disconnect();
      window.clearTimeout(timer);
    };
  }, [list, bodyRef, bodyKey]);

  // Paint: plain highlights, the ones that are cards, and the one in focus.
  const painted = registry() !== null;
  useEffect(() => {
    const reg = registry();
    if (!reg) return;
    const plain: Range[] = [];
    const cards: Range[] = [];
    const focused: Range[] = [];
    for (const h of list) {
      const p = placed.get(h.id);
      if (!p) continue;
      (h.cloze ? cards : plain).push(p.range);
      if (h.id === focusId) focused.push(p.range);
    }
    reg.set("sc-hl", makePaint(plain));
    reg.set("sc-hl-card", makePaint(cards));
    reg.set("sc-hl-focus", makePaint(focused));
    return () => {
      reg.delete("sc-hl");
      reg.delete("sc-hl-card");
      reg.delete("sc-hl-focus");
    };
  }, [list, placed, focusId]);

  // A click on painted text opens that highlight's menu.
  useEffect(() => {
    const root = bodyRef.current;
    if (!root) return;
    const onClick = (e: MouseEvent) => {
      const sel = window.getSelection();
      if (sel && !sel.isCollapsed) return;
      if ((e.target as HTMLElement).closest("button, a, input, textarea, select")) return;
      const doc = document as Document & {
        caretPositionFromPoint?: (x: number, y: number) => { offsetNode: Node; offset: number } | null;
        caretRangeFromPoint?: (x: number, y: number) => Range | null;
      };
      let node: Node | null = null;
      let offset = 0;
      const pos = doc.caretPositionFromPoint?.(e.clientX, e.clientY);
      if (pos) {
        node = pos.offsetNode;
        offset = pos.offset;
      } else {
        const r = doc.caretRangeFromPoint?.(e.clientX, e.clientY);
        if (r) {
          node = r.startContainer;
          offset = r.startOffset;
        }
      }
      if (!node) return;
      for (const [id, p] of placed) {
        try {
          if (p.range.isPointInRange(node, offset)) {
            const rect = p.range.getBoundingClientRect();
            setFocusId(id);
            setClicked({
              id,
              top: Math.min(rect.bottom + 8, window.innerHeight - 120),
              left: Math.min(Math.max(8, e.clientX - 150), window.innerWidth - 316),
            });
            return;
          }
        } catch {
          /* the range belongs to text that is gone */
        }
      }
    };
    root.addEventListener("click", onClick);
    return () => root.removeEventListener("click", onClick);
  }, [bodyRef, placed]);

  useEffect(() => {
    if (!clicked) return;
    const hide = () => setClicked(null);
    window.addEventListener("scroll", hide, true);
    window.addEventListener("resize", hide);
    return () => {
      window.removeEventListener("scroll", hide, true);
      window.removeEventListener("resize", hide);
    };
  }, [clicked]);

  const ordered = useMemo(() => {
    const on = list.filter((h) => placed.has(h.id)).sort((a, b) => placed.get(a.id)!.start - placed.get(b.id)!.start);
    const off = list.filter((h) => !placed.has(h.id));
    return [...on, ...off];
  }, [list, placed]);

  const create = useCallback(
    async (range: Range, anchor: string | undefined) => {
      const root = bodyRef.current;
      if (!root) return null;
      const index = textIndex(root);
      const sel = selectorFrom(index, range);
      if (sel.quote.length < 2) return null;
      // The same text again: keep the one there is.
      const dup = list.find((h) => h.quote === sel.quote && placed.get(h.id)?.start === sel.start);
      if (dup) return dup;
      try {
        const r = await api.createHighlight({ guideId, anchor: anchor ?? null, quote: sel.quote, prefix: sel.prefix, suffix: sel.suffix });
        setList((l) => [...l, r.highlight]);
        const inSection = list.filter((h) => (h.anchor ?? "") === (anchor ?? "")).length + 1;
        if (inSection > SOFT_CAP) {
          toast(`${inSection} highlights in this section`, {
            description: "Marking less makes revision faster. Try turning the most important one into a card instead.",
          });
        }
        return r.highlight;
      } catch (e) {
        toast.error((e as Error).message);
        return null;
      }
    },
    [bodyRef, guideId, list, placed],
  );

  const addPassage = useCallback(
    async (quote: string) => {
      const q = quote.replace(/\s+/g, " ").trim();
      if (q.length < 2) return null;
      const dup = list.find((h) => h.anchor === PASSAGE_ANCHOR && h.quote === q);
      if (dup) return dup;
      try {
        const r = await api.createHighlight({ guideId, anchor: PASSAGE_ANCHOR, quote: q, prefix: "", suffix: "" });
        setList((l) => [...l, r.highlight]);
        return r.highlight;
      } catch (e) {
        toast.error((e as Error).message);
        return null;
      }
    },
    [guideId, list],
  );

  const remove = useCallback(async (id: string) => {
    const gone = list.find((h) => h.id === id);
    setList((l) => l.filter((h) => h.id !== id));
    setClicked(null);
    try {
      await api.deleteHighlight(id);
      if (gone) {
        toast("Highlight removed", {
          action: {
            label: "Undo",
            onClick: () => {
              api
                .createHighlight({ guideId: gone.guideId, anchor: gone.anchor, quote: gone.quote, prefix: gone.prefix, suffix: gone.suffix, note: gone.note })
                .then(async (r) => {
                  const h = gone.cloze ? (await api.makeHighlightCard(r.highlight.id, gone.cloze)).highlight : r.highlight;
                  setList((l) => [...l, h]);
                }, () => undefined);
            },
          },
        });
      }
    } catch (e) {
      if (gone) setList((l) => [...l, gone]);
      toast.error((e as Error).message);
    }
  }, [list]);

  const saveCard = useCallback(async (id: string, cloze: string, note: string) => {
    const cur = list.find((h) => h.id === id);
    let h = (await api.makeHighlightCard(id, cloze)).highlight;
    if (cur && note.trim() !== cur.note) h = (await api.updateHighlight(id, { note: note.trim() })).highlight;
    setList((l) => l.map((x) => (x.id === id ? h : x)));
  }, [list]);

  const removeCard = useCallback(async (id: string) => {
    const h = (await api.removeHighlightCard(id)).highlight;
    setList((l) => l.map((x) => (x.id === id ? h : x)));
  }, []);

  const focus = useCallback(
    (id: string) => {
      const p = placed.get(id);
      if (!p) return;
      setFocusId(id);
      const el = p.range.startContainer.parentElement;
      el?.scrollIntoView({ behavior: "smooth", block: "center" });
      window.setTimeout(() => setFocusId((f) => (f === id ? null : f)), 2200);
    },
    [placed],
  );

  return {
    list,
    placed,
    ordered,
    create,
    addPassage,
    remove,
    saveCard,
    removeCard,
    focus,
    clicked,
    closeClicked: () => {
      setClicked(null);
      setFocusId(null);
    },
    painted,
  };
}

/** A highlight's line with its key phrase hidden until tapped. */
export const BlankedQuote: React.FC<{ quote: string; cloze: string | null; reveal?: boolean }> = ({ quote, cloze, reveal }) => {
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(Boolean(reveal)), [reveal, quote]);
  const parts = blankOut(quote, cloze ?? suggestCloze(quote));
  if (!parts.hidden) return <span>{quote}</span>;
  return (
    <span>
      {parts.before}
      <button
        type="button"
        className="hl-blank"
        data-open={open}
        aria-label={open ? `Hide: ${parts.hidden}` : "Show the hidden words"}
        onClick={() => setOpen((o) => !o)}
      >
        {open ? parts.hidden : "   "}
      </button>
      {parts.after}
    </span>
  );
};

/** Pick the words a card hides: tap a word, tap another to take the words between. */
export const CardDialog: React.FC<{
  highlight: Highlight | null;
  onClose: () => void;
  onSave: (cloze: string, note: string) => Promise<void>;
  onRemoveCard?: () => Promise<void>;
}> = ({ highlight, onClose, onSave, onRemoveCard }) => {
  const tokens = useMemo(() => (highlight ? highlight.quote.split(/(\s+)/) : []), [highlight]);
  const [span, setSpan] = useState<[number, number] | null>(null);
  const [anchorTok, setAnchorTok] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!highlight) return;
    setErr(null);
    setNote(highlight.note);
    setAnchorTok(null);
    const want = highlight.cloze ?? suggestCloze(highlight.quote);
    if (!want) return setSpan(null);
    const at = highlight.quote.indexOf(want);
    let pos = 0;
    let a = -1;
    let b = -1;
    tokens.forEach((t, i) => {
      const s = pos;
      pos += t.length;
      if (!t.trim()) return;
      if (pos > at && s < at + want.length) {
        if (a < 0) a = i;
        b = i;
      }
    });
    setSpan(a >= 0 ? [a, b] : null);
  }, [highlight, tokens]);

  if (!highlight) return null;
  const cloze = span ? tokens.slice(span[0], span[1] + 1).join("").trim().replace(/^[^\w]+|[^\w)%]+$/g, "") : "";
  // First tap picks one word; a second tap stretches to it; a third starts again.
  const tap = (i: number) => {
    if (anchorTok === null) {
      setSpan([i, i]);
      setAnchorTok(i);
    } else {
      setSpan([Math.min(anchorTok, i), Math.max(anchorTok, i)]);
      setAnchorTok(null);
    }
  };
  const save = async () => {
    if (!cloze) return setErr("Tap the words the card should hide.");
    setBusy(true);
    setErr(null);
    try {
      await onSave(cloze, note);
      onClose();
      toast.success("Card added to Review", { description: "It comes back tomorrow, then further apart as you remember it." });
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog.Root open onOpenChange={(o) => !o && onClose()}>
      <Dialog.Portal>
        <Dialog.Backdrop className="sc-backdrop" />
        <Dialog.Popup className="sc-dialog hl-card-dialog">
          <div className="sc-dialog-head">
            <Dialog.Title className="sc-dialog-title">{highlight.cloze ? "Edit card" : "Make a review card"}</Dialog.Title>
            <Dialog.Close className="icon-btn" aria-label="Close">
              <X size={14} />
            </Dialog.Close>
          </div>
          <p className="hl-card-help">Tap the words to hide. Tap a second word to hide everything between them.</p>
          <p className="hl-card-quote">
            {tokens.map((t, i) =>
              t.trim() ? (
                <button
                  key={i}
                  type="button"
                  className="hl-tok"
                  data-on={Boolean(span && i >= span[0] && i <= span[1])}
                  onClick={() => tap(i)}
                >
                  {t}
                </button>
              ) : (
                <span key={i}>{t}</span>
              ),
            )}
          </p>
          <div className="hl-card-preview">
            <span className="hl-card-label">The card will ask</span>
            <span>{cloze ? <BlankedQuote quote={highlight.quote} cloze={cloze} /> : "…"}</span>
          </div>
          <label className="hl-card-label" htmlFor="hl-card-note">
            Why it matters (optional, shown on the back)
          </label>
          <textarea
            id="hl-card-note"
            className="hl-card-note"
            rows={2}
            value={note}
            placeholder="e.g. the reason an interviewer cares about this"
            onChange={(e) => setNote(e.target.value)}
          />
          {err && <p className="prep-error">{err}</p>}
          <div className="hl-card-actions">
            {highlight.cloze && onRemoveCard ? (
              <button
                className="link-btn"
                disabled={busy}
                onClick={async () => {
                  await onRemoveCard();
                  onClose();
                }}
              >
                Stop reviewing this
              </button>
            ) : (
              <span />
            )}
            <button className="btn-primary" disabled={busy || !cloze} onClick={save}>
              <Layers size={14} aria-hidden /> {highlight.cloze ? "Save card" : "Add to Review"}
            </button>
          </div>
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );
};

/** The menu on a clicked highlight. */
export const HighlightMenu: React.FC<{
  hl: GuideHighlightsApi;
  onNote: (h: Highlight) => void;
  onCard: (h: Highlight) => void;
}> = ({ hl, onNote, onCard }) => {
  const c = hl.clicked;
  const h = c ? hl.list.find((x) => x.id === c.id) : null;
  useEffect(() => {
    if (!c) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && hl.closeClicked();
    const onDown = (e: MouseEvent) => {
      if (!(e.target as HTMLElement).closest(".hl-menu")) hl.closeClicked();
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onDown);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("mousedown", onDown);
    };
  }, [c, hl]);
  if (!c || !h) return null;
  return (
    <div className="hl-menu" style={{ top: c.top, left: c.left }} role="menu" aria-label="Highlight">
      {h.note && <p className="hl-menu-note">{h.note}</p>}
      <div className="hl-menu-btns">
        <button role="menuitem" className="hl-menu-btn" onClick={() => (hl.closeClicked(), onCard(h))}>
          <Layers size={14} aria-hidden /> {h.cloze ? "Edit card" : "Make card"}
        </button>
        <button role="menuitem" className="hl-menu-btn" onClick={() => (hl.closeClicked(), onNote(h))}>
          <NotebookPen size={14} aria-hidden /> Note
        </button>
        <button role="menuitem" className="hl-menu-btn" data-danger onClick={() => hl.remove(h.id)}>
          <Trash2 size={14} aria-hidden /> Remove
        </button>
      </div>
    </div>
  );
};

/** "My highlights" for one guide: in reading order, by section, with a Revise mode that hides the key words. */
export const HighlightsPanel: React.FC<{
  hl: GuideHighlightsApi;
  sectionName: (anchor: string) => string | undefined;
  /** Where a highlight that is not on screen lives, when it is in the other layer of a two-layer lesson. */
  elsewhere?: (h: Highlight) => string | null;
  onCard: (h: Highlight) => void;
  /** After "Show in text": closes the sheet on smaller screens. */
  onShown?: () => void;
}> = ({ hl, sectionName, elsewhere, onCard, onShown }) => {
  const [revise, setRevise] = useState(false);
  const [revealAll, setRevealAll] = useState(false);
  const cards = hl.list.filter((h) => h.cloze).length;

  if (!hl.list.length) {
    return (
      <div className="hl-panel">
        <div className="hl-empty">
          <Highlighter size={18} aria-hidden />
          <p>
            <b>Mark a little, after you read a section.</b> Select a line that matters and choose Highlight. Turn the key ones into cards:
            recalling a line later fixes it in memory far better than rereading it.
          </p>
        </div>
      </div>
    );
  }

  let lastSection: string | null | undefined;
  return (
    <div className="hl-panel">
      <div className="hl-panel-head">
        <span>
          {hl.list.length} highlight{hl.list.length === 1 ? "" : "s"}
          {cards ? ` · ${cards} in Review` : ""}
        </span>
        <div className="hl-panel-tools">
          {revise && (
            <button className="link-btn" onClick={() => setRevealAll((r) => !r)}>
              {revealAll ? "Hide all" : "Show all"}
            </button>
          )}
          <button className="btn-secondary hl-revise-btn" aria-pressed={revise} onClick={() => (setRevise((r) => !r), setRevealAll(false))}>
            {revise ? <EyeOff size={13} aria-hidden /> : <Eye size={13} aria-hidden />} {revise ? "Revising" : "Revise"}
          </button>
        </div>
      </div>
      {revise && <p className="hl-panel-hint">Say the hidden words before you tap. Guessing first is what makes it stick.</p>}
      {!hl.painted && <p className="hl-panel-hint">This browser can't paint highlights in the text, but they are all listed here.</p>}
      <ol className="hl-list">
        {hl.ordered.map((h) => {
          const on = hl.placed.has(h.id);
          const where = on ? null : (elsewhere?.(h) ?? null);
          const sec = on ? (h.anchor ? (sectionName(h.anchor) ?? null) : null) : where ? where : "Couldn't place in the current text";
          const head = sec !== lastSection ? sec : undefined;
          lastSection = sec;
          return (
            <li key={h.id} className="hl-item" data-orphan={!on && !where}>
              {head && <div className="hl-item-section">{head}</div>}
              <blockquote className="hl-item-quote">
                {revise ? <BlankedQuote quote={h.quote} cloze={h.cloze} reveal={revealAll} /> : h.quote}
              </blockquote>
              {h.note && <p className="hl-item-note">{h.note}</p>}
              <div className="hl-item-actions">
                {on && (
                  <button
                    className="link-btn"
                    onClick={() => {
                      onShown?.();
                      window.setTimeout(() => hl.focus(h.id), onShown ? 250 : 0);
                    }}
                  >
                    Show in text
                  </button>
                )}
                <button className="link-btn" onClick={() => onCard(h)}>
                  {h.cloze ? (
                    <span className="hl-card-badge">
                      <Layers size={12} aria-hidden /> In Review
                    </span>
                  ) : (
                    "Make card"
                  )}
                </button>
                <button className="link-btn hl-remove" onClick={() => hl.remove(h.id)} aria-label="Remove highlight">
                  <Trash2 size={13} aria-hidden />
                </button>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
};

/** The Today wrap-up's few highlights to recall: the same ones all day, older and rarely seen ones first. */
export const TodayHighlights: React.FC<{ onOpenGuide: (id: string) => void }> = ({ onOpenGuide }) => {
  const [items, setItems] = useState<(Highlight & { guideTitle: string })[]>([]);
  useEffect(() => {
    api.highlightsToday().then(
      (r) => setItems(r.items),
      () => setItems([]),
    );
  }, []);
  if (!items.length) return null;
  return (
    <div className="today-hl" aria-label="Highlights to recall">
      <div className="today-hl-head">
        <Highlighter size={13} aria-hidden /> Recall {items.length === 1 ? "a line" : `${items.length} lines`} you highlighted
        <span className="today-side-dim"> · say the hidden words, then tap</span>
      </div>
      <ul className="today-hl-list">
        {items.map((h) => (
          <li key={h.id}>
            <p className="today-hl-quote">
              <BlankedQuote quote={h.quote} cloze={h.cloze} />
            </p>
            <button className="link-btn today-hl-src" onClick={() => onOpenGuide(h.guideId)}>
              {h.guideTitle}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
};
