import React, { useEffect, useMemo, useState } from "react";
import { BookOpen, Check, Highlighter, Layers, NotebookPen, ScrollText } from "lucide-react";
import { prepApi, type PrepWeekSummary, type ShelfItem, type ShelfType } from "../api/prep";
import { SHELF_TYPES } from "../copy";

interface ShelfViewProps {
  onOpen: (guideId: string) => void;
  /** The six DDIA chapter summaries that used to be the Reading list. */
  onOpenDdia: () => void;
}

type TypeFilter = ShelfType | "all";

/** The HLD part of a week's focus line ("Trees and BSTs; patterns; service tier and caching" → "Service tier and caching"). */
function hldFocus(focus: string | undefined): string {
  const last = (focus ?? "").split(";").pop()?.trim() ?? "";
  return last ? last.charAt(0).toUpperCase() + last.slice(1) : "";
}

const shortDate = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" });

export const ShelfCard: React.FC<{ item: ShelfItem; onOpen: (id: string) => void; compact?: boolean }> = ({ item, onOpen, compact }) => {
  const r = item.read;
  return (
    <button className="library-card shelf-card" data-read={Boolean(item.readOn)} onClick={() => onOpen(item.id)}>
      <span className="shelf-card-top">
        <span className="shelf-type" data-type={r.type}>
          {SHELF_TYPES[r.type].label}
        </span>
        {item.readOn && (
          <span className="shelf-read-mark" title={`Marked read on ${shortDate(item.readOn)}`}>
            <Check size={12} aria-hidden /> Read
          </span>
        )}
      </span>
      <span className="library-card-title">{item.title}</span>
      <span className="shelf-card-source">
        {r.publisher}
        {r.year ? ` · ${r.year}` : ""}
      </span>
      {!compact && <span className="library-card-sig">{item.summary}</span>}
      <span className="library-card-meta shelf-card-meta">
        <span>Original about {r.minutes} min</span>
        {item.highlights > 0 && (
          <span className="shelf-count" aria-label={`${item.highlights} highlights`}>
            <Highlighter size={11} aria-hidden /> {item.highlights}
          </span>
        )}
        {item.cards > 0 && (
          <span className="shelf-count" aria-label={`${item.cards} review cards`}>
            <Layers size={11} aria-hidden /> {item.cards}
          </span>
        )}
        {item.notes > 0 && (
          <span className="shelf-count" aria-label={`${item.notes} notes`}>
            <NotebookPen size={11} aria-hidden /> {item.notes}
          </span>
        )}
      </span>
    </button>
  );
};

/**
 * The Engineer's shelf: papers, engineering blogs and postmortems that deepen the plan's HLD chapters. Each
 * entry opens our short brief, with a link to the original; highlights, notes and cards work as in any guide.
 */
export const ShelfView: React.FC<ShelfViewProps> = ({ onOpen, onOpenDdia }) => {
  const [items, setItems] = useState<ShelfItem[] | null>(null);
  const [weeks, setWeeks] = useState<PrepWeekSummary[]>([]);
  const [current, setCurrent] = useState<number | null>(null);
  const [type, setType] = useState<TypeFilter>("all");
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    prepApi.shelf().then(
      (r) => setItems(r.items),
      (e) => setError((e as Error).message),
    );
    prepApi.plan().then(
      (p) => {
        setWeeks(p.weeks);
        setCurrent(p.plan ? (p.currentWeek ?? null) : null);
      },
      () => undefined,
    );
  }, []);

  const shown = useMemo(
    () => (items ?? []).filter((i) => (type === "all" || i.read.type === type) && (!unreadOnly || !i.readOn)),
    [items, type, unreadOnly],
  );
  // Each entry sits under the first week that suggests it.
  const byWeek = useMemo(() => {
    const m = new Map<number, ShelfItem[]>();
    for (const i of shown) {
      const w = Math.min(...i.read.weeks);
      m.set(w, [...(m.get(w) ?? []), i]);
    }
    return [...m.entries()].sort((a, b) => a[0] - b[0]);
  }, [shown]);
  const thisWeek = useMemo(
    () => (current ? (items ?? []).filter((i) => i.read.weeks.includes(current) && !i.readOn) : []),
    [items, current],
  );

  const all = items ?? [];
  const read = all.filter((i) => i.readOn).length;
  const marks = all.reduce((n, i) => n + i.highlights, 0);
  const cards = all.reduce((n, i) => n + i.cards, 0);
  const counts = (t: TypeFilter) => (t === "all" ? all.length : all.filter((i) => i.read.type === t).length);

  if (error) return <div className="library-body"><p className="prep-error">{error}</p></div>;

  return (
    <div className="library-body shelf">
      <div className="shelf-head">
        <p className="library-intro">
          Papers, engineering blogs and postmortems that go deeper than the chapters. Each one opens a five-minute brief: why
          it matters, what to look for, and the key ideas. Then read the original, highlight the lines worth keeping and turn
          the best ones into review cards.
        </p>
        {items && (
          <dl className="shelf-stats" aria-label="Your shelf">
            <div>
              <dt>Read</dt>
              <dd>
                {read} <span>of {all.length}</span>
              </dd>
            </div>
            <div>
              <dt>Highlights</dt>
              <dd>{marks}</dd>
            </div>
            <div>
              <dt>Cards</dt>
              <dd>{cards}</dd>
            </div>
          </dl>
        )}
      </div>

      {thisWeek.length > 0 && (
        <section className="shelf-now" aria-label="Suggested this week">
          <h2 className="library-group-title">
            <BookOpen size={14} aria-hidden /> Goes with this week (week {current})
          </h2>
          <div className="shelf-now-row">
            {thisWeek.slice(0, 4).map((i) => (
              <ShelfCard key={i.id} item={i} onOpen={onOpen} compact />
            ))}
          </div>
        </section>
      )}

      <div className="shelf-filters" role="group" aria-label="Filter the shelf">
        {(["all", "paper", "article", "postmortem", "reference"] as TypeFilter[]).map((t) => (
          <button key={t} className="chip-btn" data-active={type === t} aria-pressed={type === t} onClick={() => setType(t)}>
            {t === "all" ? "All" : SHELF_TYPES[t].plural} <span className="shelf-filter-n">{counts(t)}</span>
          </button>
        ))}
        <label className="shelf-unread">
          <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} /> Not read yet
        </label>
      </div>

      {!items && <div className="library-empty">Loading the shelf…</div>}
      {items && shown.length === 0 && <div className="library-empty">Nothing here with these filters.</div>}

      {byWeek.map(([w, list]) => {
        const focus = hldFocus(weeks.find((x) => x.week === w)?.focus);
        return (
          <section key={w} className="library-group" aria-label={`Week ${w}`}>
            <h2 className="library-group-title">
              Week {w}
              {focus && <span className="shelf-week-focus"> · {focus}</span>}
              {current === w && <span className="pill-preview shelf-now-pill">This week</span>}
            </h2>
            <div className="library-grid">
              {list.map((i) => (
                <ShelfCard key={i.id} item={i} onOpen={onOpen} />
              ))}
            </div>
          </section>
        );
      })}

      <section className="library-group shelf-book-notes" aria-label="Book notes">
        <h2 className="library-group-title">Book notes</h2>
        <div className="library-grid">
          <button className="library-card" onClick={onOpenDdia}>
            <span className="shelf-card-top">
              <span className="shelf-type" data-type="reference">
                Our summaries
              </span>
            </span>
            <span className="library-card-title">
              <ScrollText size={14} aria-hidden /> Designing Data-Intensive Applications, six chapter summaries
            </span>
            <span className="library-card-sig">
              The old Reading list: our notes on storage, replication, partitioning, transactions and streams. Also shown at
              the end of the matching chapters.
            </span>
          </button>
        </div>
      </section>
    </div>
  );
};

/** "On the shelf" for one chapter, chapter guide or timed design: the outside reading that goes with it. */
export const ShelfLinks: React.FC<{ forRef: string; onOpen: (guideId: string) => void; title?: string }> = ({ forRef, onOpen, title }) => {
  const [items, setItems] = useState<ShelfItem[]>([]);
  useEffect(() => {
    let live = true;
    prepApi.shelf(forRef).then(
      (r) => live && setItems(r.items),
      () => undefined,
    );
    return () => {
      live = false;
    };
  }, [forRef]);
  if (items.length === 0) return null;
  return (
    <section className="shelf-links" aria-label="On the Engineer's shelf">
      <div className="chapter-further-head">{title ?? "On the Engineer's shelf"}</div>
      <ul>
        {items.map((i) => (
          <li key={i.id}>
            <button className="link-btn shelf-link" onClick={() => onOpen(i.id)}>
              {i.title}
            </button>
            <span className="shelf-link-meta">
              {" "}
              · {SHELF_TYPES[i.read.type].label}, {i.read.publisher}
              {i.readOn ? " · read" : ""}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
};
