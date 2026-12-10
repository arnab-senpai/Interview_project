/**
 * Finding highlighted text again in a rendered guide.
 *
 * A highlight is stored as its quote plus a little text before and after it (prefix, suffix), as in the
 * W3C TextQuoteSelector. The guide's text is read with whitespace collapsed, so line breaks in the
 * Markdown or the HTML do not matter. When the exact quote is gone (the guide was edited), the start and
 * end of the quote are looked for instead, so a highlight survives small rewrites.
 */

export interface TextIndex {
  /** The text under the root, whitespace collapsed to single spaces. */
  text: string;
  /** For each character of `text`, the text node and offset it came from. */
  map: { node: Text; offset: number }[];
}

export interface QuoteSelector {
  quote: string;
  prefix: string;
  suffix: string;
}

export interface Located {
  start: number;
  end: number;
  /** False when the quote was found only roughly: the stored quote should be updated. */
  exact: boolean;
}

export const CONTEXT = 32;

const SKIP = "script, style, button, input, textarea, select, .guide-fig-chip, [data-no-highlight]";

/** Read every visible text node under `root`, collapsing whitespace. */
export function textIndex(root: HTMLElement): TextIndex {
  const map: TextIndex["map"] = [];
  let text = "";
  let lastSpace = true;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode(n) {
      const p = (n as Text).parentElement;
      if (!p || p.closest(SKIP)) return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    },
  });
  for (let n = walker.nextNode() as Text | null; n; n = walker.nextNode() as Text | null) {
    const s = n.data;
    for (let i = 0; i < s.length; i++) {
      const c = s[i];
      if (/\s/.test(c)) {
        if (lastSpace) continue;
        text += " ";
        lastSpace = true;
      } else {
        text += c;
        lastSpace = false;
      }
      map.push({ node: n, offset: i });
    }
  }
  return { text, map };
}

/** The index position of a DOM point (first indexed character at or after it). */
function positionOf(index: TextIndex, node: Node, offset: number): number {
  // The map is in document order, so search it by halves.
  const point = document.createRange();
  point.setStart(node, offset);
  const probe = document.createRange();
  let lo = 0;
  let hi = index.map.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    const m = index.map[mid];
    probe.setStart(m.node, m.offset);
    if (probe.compareBoundaryPoints(Range.START_TO_START, point) >= 0) hi = mid;
    else lo = mid + 1;
  }
  return lo;
}

const norm = (s: string) => s.replace(/\s+/g, " ").trim();

/** A selector for a selected range: its text and the words around it. */
export function selectorFrom(index: TextIndex, range: Range, max = 500): QuoteSelector & { start: number } {
  const start = positionOf(index, range.startContainer, range.startOffset);
  const quote = norm(range.toString()).slice(0, max);
  let at = index.text.indexOf(quote, Math.max(0, start - 2));
  if (at < 0) at = start;
  return {
    start: at,
    quote,
    prefix: index.text.slice(Math.max(0, at - CONTEXT), at),
    suffix: index.text.slice(at + quote.length, at + quote.length + CONTEXT),
  };
}

function allIndexes(hay: string, needle: string): number[] {
  const out: number[] = [];
  if (!needle) return out;
  for (let i = hay.indexOf(needle); i >= 0; i = hay.indexOf(needle, i + 1)) out.push(i);
  return out;
}

/** How well the text around position [start, end) agrees with the stored prefix and suffix. */
function contextScore(text: string, start: number, end: number, sel: QuoteSelector): number {
  let s = 0;
  const before = text.slice(Math.max(0, start - sel.prefix.length), start);
  for (let i = 1; i <= Math.min(before.length, sel.prefix.length) && before[before.length - i] === sel.prefix[sel.prefix.length - i]; i++) s++;
  const after = text.slice(end, end + sel.suffix.length);
  for (let i = 0; i < Math.min(after.length, sel.suffix.length) && after[i] === sel.suffix[i]; i++) s++;
  return s;
}

/** Where the quote is now, or null when it cannot be placed. */
export function locate(index: TextIndex, sel: QuoteSelector): Located | null {
  const text = index.text;
  const quote = norm(sel.quote);
  if (!quote) return null;
  const pick = (cands: { start: number; end: number }[], exact: boolean): Located | null => {
    if (!cands.length) return null;
    let best = cands[0];
    let bestScore = -1;
    for (const c of cands) {
      const s = contextScore(text, c.start, c.end, sel);
      if (s > bestScore) [best, bestScore] = [c, s];
    }
    return { ...best, exact };
  };

  const exact = pick(allIndexes(text, quote).map((i) => ({ start: i, end: i + quote.length })), true);
  if (exact) return exact;

  // Case or punctuation changed: try case-insensitively.
  const lower = text.toLowerCase();
  const loose = pick(allIndexes(lower, quote.toLowerCase()).map((i) => ({ start: i, end: i + quote.length })), false);
  if (loose) return loose;

  // The words changed a little: take spans that start like the quote, end like it, or both, and keep the
  // one most like the quote (by shared letter pairs), if it is alike enough.
  if (quote.length < 20) return null;
  const k = Math.min(24, Math.floor(quote.length / 3));
  const q = quote.toLowerCase();
  const head = q.slice(0, k);
  const tail = q.slice(-k);
  const cands: { start: number; end: number }[] = [];
  for (const h of allIndexes(lower, head)) {
    cands.push({ start: h, end: Math.min(text.length, h + quote.length) });
    const t = lower.indexOf(tail, h + k);
    if (t >= 0 && t + k - h <= quote.length * 1.5 + 20) cands.push({ start: h, end: t + k });
  }
  for (const t of allIndexes(lower, tail)) cands.push({ start: Math.max(0, t + k - quote.length), end: t + k });
  let best: Located | null = null;
  let bestSim = 0.7;
  for (const c of cands) {
    const sim = likeness(q, lower.slice(c.start, c.end));
    if (sim > bestSim) [best, bestSim] = [{ ...c, exact: false }, sim];
  }
  return best;
}

/** Dice similarity of two strings' letter pairs: 1 for the same text, near 0 for unrelated text. */
function likeness(a: string, b: string): number {
  if (a.length < 2 || b.length < 2) return a === b ? 1 : 0;
  const pairs = new Map<string, number>();
  for (let i = 0; i < a.length - 1; i++) pairs.set(a.slice(i, i + 2), (pairs.get(a.slice(i, i + 2)) ?? 0) + 1);
  let hit = 0;
  for (let i = 0; i < b.length - 1; i++) {
    const p = b.slice(i, i + 2);
    const n = pairs.get(p) ?? 0;
    if (n > 0) {
      hit++;
      pairs.set(p, n - 1);
    }
  }
  return (2 * hit) / (a.length + b.length - 2);
}

/** A DOM range for index positions [start, end). */
export function toRange(index: TextIndex, start: number, end: number): Range | null {
  const a = index.map[start];
  const b = index.map[Math.max(start, end - 1)];
  if (!a || !b) return null;
  const r = document.createRange();
  r.setStart(a.node, a.offset);
  r.setEnd(b.node, b.offset + 1);
  return r;
}

/** The selector for text found at [start, end): used to update a highlight found only roughly. */
export function selectorAt(index: TextIndex, start: number, end: number): QuoteSelector {
  return {
    quote: index.text.slice(start, end),
    prefix: index.text.slice(Math.max(0, start - CONTEXT), start),
    suffix: index.text.slice(end, end + CONTEXT),
  };
}

const STOP = new Set(
  "the a an and or but of to in on at for with by from as is are was were be been it its this that these those you your we our they their when then than which what who how why where into out up down over under not no so if can will would should may might must do does did done has have had use used using each every any all more most less one two".split(
    " ",
  ),
);

/**
 * A good phrase to hide on a card: a number with its unit, then an acronym or code-like term,
 * then the longest content word. The learner can pick another.
 */
export function suggestCloze(quote: string): string | null {
  const num = quote.match(/\b\d[\d.,]*\s?(?:ms|s|sec|seconds|minutes|hours|days|%|x|k|K|M|KB|MB|GB|TB|QPS|rps|ops)?\b/);
  if (num && num[0].trim().length > 0) return num[0].trim();
  const term = quote.match(/\b(?:[A-Z]{2,}[A-Za-z0-9-]*|[a-z]+[A-Z][A-Za-z0-9]*|[a-z_]+\(\)|[a-z]+_[a-z_]+)\b/);
  if (term) return term[0];
  const words = quote.match(/[A-Za-z][A-Za-z'-]{3,}/g) ?? [];
  const content = words.filter((w) => !STOP.has(w.toLowerCase()));
  if (!content.length) return null;
  const best = content.reduce((a, b) => (b.length > a.length ? b : a));
  return best === quote.trim() ? null : best;
}

/** The quote with its hidden phrase replaced by a blank. */
export function blankOut(quote: string, cloze: string | null): { before: string; hidden: string | null; after: string } {
  if (!cloze) return { before: quote, hidden: null, after: "" };
  const i = quote.indexOf(cloze);
  if (i < 0) return { before: quote, hidden: null, after: "" };
  return { before: quote.slice(0, i), hidden: cloze, after: quote.slice(i + cloze.length) };
}
