import { useId, useMemo } from "react";
import type { BarsPicture, LineRecording, LineStep, NodeRow, NodesPicture, Value } from "../../api/interactive";
import { text } from "./values";

/** Nodes, trees and bars of time: the pictures that need drawing, not only cells. */

export const R = 21; // half a node's height
export const width = (label: string) => Math.max(2 * R, label.length * 8 + 18);

export interface Drawn {
  id: number;
  label: string;
  x: number;
  y: number;
}

export function Node({ n, tone, note }: { n: Drawn; tone?: "now" | "open" | "at"; note?: string }) {
  const w = width(n.label);
  return (
    <g className="il-node" data-tone={tone} transform={`translate(${n.x} ${n.y})`}>
      <rect x={-w / 2} y={-R} width={w} height={2 * R} rx={R} />
      <text dy="0.35em">{n.label}</text>
      {note !== undefined && (
        <g className="il-gave" transform={`translate(${w / 2 - 4} ${-R})`}>
          <rect x={-2} y={-10} width={note.length * 7.5 + 14} height={20} rx={10} />
          <text x={note.length * 3.75 + 5} dy="0.35em">
            {note}
          </text>
        </g>
      )}
    </g>
  );
}

export const Heads = ({ id }: { id: string }) => (
  <defs>
    <marker id={id} viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 8 4 0 8Z" />
    </marker>
  </defs>
);

/** Where each node of a list stands. Nobody moves during a run, so that only the arrows change. */
function places(steps: LineStep[]): Array<{ row: number; col: number }> {
  const rows: number[][] = [];
  const known = new Set<number>();
  for (const { nodes = [] } of steps) {
    for (let id = known.size; id < nodes.length; id++) {
      const next = nodes[id].slice(1).find((x) => typeof x === "number" && known.has(x));
      const before = nodes.findIndex((n, k) => known.has(k) && n.slice(1).includes(id));
      const row = rows.find((r) => r.includes((before >= 0 ? before : next) as number));
      if (row && before >= 0) row.splice(row.indexOf(before) + 1, 0, id);
      else if (row) row.splice(row.indexOf(next as number), 0, id);
      else rows.push([id]);
      known.add(id);
    }
  }
  const out: Array<{ row: number; col: number }> = [];
  rows.forEach((r, row) => {
    // A row that starts later stands under the gap it will be tied into.
    let from = 0;
    for (const { nodes = [] } of row ? steps : []) {
      const next = nodes[r[r.length - 1]]?.slice(1).find((x) => typeof x === "number" && out[x]);
      const before = nodes.findIndex((n, k) => out[k] && n.slice(1).includes(r[0]));
      if (typeof next === "number") from = Math.max(0, out[next].col - r.length + 0.5);
      else if (before >= 0) from = out[before].col + 0.5;
      else continue;
      break;
    }
    r.forEach((id, col) => (out[id] = { row, col: from + col }));
  });
  return out;
}

type Spot = { row: number; col: number };

/**
 * One moment of a list whose nodes know both neighbours. The chain stands in order from its front end, and a node
 * that isn't tied in (its neighbours don't point back) stands below its gap. One that nobody holds any more is left out.
 */
function placesBothWays(step: LineStep, pointers: string[]): Spot[] {
  const nodes = step.nodes ?? [];
  const out: Spot[] = [];
  const id = (v: Value | undefined) => (typeof v === "number" ? v : undefined);
  const pointedAt = (k: number, link: number) => nodes.some((n) => id(n[link]) === k);
  const walk = (start: number): number[] => {
    const chain: number[] = [];
    for (let k: number | undefined = start; k !== undefined && !chain.includes(k); k = id(nodes[k][1])) chain.push(k);
    return chain;
  };
  const starts = nodes.map((_, k) => k).filter((k) => id(nodes[k][2]) === undefined && id(nodes[k][1]) !== undefined);
  const main = starts.map(walk).sort((a, b) => b.length - a.length)[0] ?? [];
  main.forEach((k, col) => (out[k] = { row: 0, col }));
  const taken = new Set<number>();
  nodes.forEach((n, k) => {
    if (out[k] || !(pointers.some((p) => step.at?.[p] === k) || pointedAt(k, 1) || pointedAt(k, 2))) return;
    const [next, prev] = [out[id(n[1]) ?? -1], out[id(n[2]) ?? -1]];
    let col = next?.row === 0 ? Math.max(0, next.col - 0.5) : prev?.row === 0 ? prev.col + 0.5 : 0;
    while (taken.has(col)) col++;
    taken.add(col);
    out[k] = { row: 1, col };
  });
  return out;
}

function Chain({ picture, recording, at }: { picture: NodesPicture; recording: LineRecording; at: number }) {
  const { steps } = recording;
  const head = useId(); // an id twice on the page would take the arrowheads from a pane that may be hidden
  const pointers = picture.pointers;
  const moments = useMemo(() => {
    if (picture.links.length === 2) return steps.map((s) => placesBothWays(s, pointers));
    const fixed = places(steps);
    return steps.map(() => fixed);
  }, [steps, picture.links, pointers]);
  const spots = moments[at];
  const step = steps[at];
  const nodes = step.nodes ?? [];
  const before = at > 0 ? steps[at - 1].nodes ?? [] : nodes;
  const labels = useMemo(() => steps.flatMap((s) => (s.nodes ?? []).map((n) => text(n[0]).length)), [steps]);
  const gap = Math.max(...labels, 3) * 8 + 54;
  // Room for the arcs above and for as many names as ever stand under one node.
  const stacked = useMemo(
    () => Math.max(1, ...steps.map((s) => Math.max(0, ...(s.nodes ?? []).map((_, id) => pointers.filter((p) => s.at?.[p] === id).length)))),
    [steps, pointers],
  );
  const [top, high] = [58, 2 * R + 22 + stacked * 17];
  const place = (id: number): Drawn => ({ id, label: text(nodes[id][0]), x: gap / 2 + spots[id].col * gap, y: top + spots[id].row * (high + 36) });
  // The whole run needs the same room, so that nothing jumps from step to step.
  const all = moments.flatMap((m) => m.filter(Boolean));
  if (!all.length) return <p className="il-empty">Nothing is tied together yet.</p>;
  const cols = Math.max(...all.map((s) => s.col)) + 1;
  const rows = Math.max(...all.map((s) => s.row)) + 1;
  const [w, h] = [cols * gap, top - R + rows * (high + 36) - 30];
  return (
    <div className="il-graph" tabIndex={0} role="img" aria-label={nodes.map((n) => `${text(n[0])} points to ${typeof n[1] === "number" ? text(nodes[n[1]][0]) : "None"}`).join(", ")}>
      <svg viewBox={`0 0 ${w} ${h}`} style={{ width: w, minWidth: Math.min(w, 480) }} aria-hidden>
        <Heads id={head} />
        {nodes.map((n, id) => {
          if (!spots[id]) return null;
          const a = place(id);
          const half = width(a.label) / 2;
          return n.slice(1).map((to, k) => {
            const hot = before[id] !== undefined && before[id][k + 1] !== to;
            if (typeof to !== "number") return k ? null : <path key={k} className="il-none" data-hot={hot} d={`M${a.x + half} ${a.y - 6}h10m0 -5v10`} />;
            if (!spots[to]) return null;
            const b = place(to);
            const bh = width(b.label) / 2;
            let d: string;
            if (a.y === b.y && Math.abs(spots[id].col - spots[to].col) === 1) {
              const way = Math.sign(b.x - a.x);
              const y = a.y + (way > 0 ? -6 : 6); // two arrows can share the gap
              d = `M${a.x + way * half} ${y}H${b.x - way * bh}`;
            } else if (id === to) d = `M${a.x - 8} ${a.y - R}q-6 -26 8 -26t8 26`;
            else if (a.y === b.y) {
              const lift = Math.min(38, 14 + Math.abs(spots[id].col - spots[to].col) * 8);
              d = `M${a.x} ${a.y - R}C${a.x} ${a.y - R - lift} ${b.x} ${b.y - R - lift} ${b.x} ${b.y - R}`;
            } else {
              const down = b.y > a.y ? 1 : -1;
              const side = Math.sign(b.x - a.x);
              d = `M${a.x + side * half * 0.75} ${a.y + down * R * 0.75}L${b.x - side * bh * 0.55} ${b.y - down * R * 0.9}`;
            }
            return <path key={k} className="il-arrow" data-hot={hot} d={d} markerEnd={`url(#${head})`} />;
          });
        })}
        {nodes.map((_, id) => {
          if (!spots[id]) return null;
          const n = place(id);
          const names = pointers.filter((p) => step.at?.[p] === id);
          return (
            <g key={id}>
              <Node n={n} tone={names.length ? "at" : undefined} />
              {names.map((p, k) => (
                <text key={p} className="il-at" data-hot={at > 0 && steps[at - 1].at?.[p] !== id} x={n.x} y={n.y + R + 17 + k * 17}>
                  {p}
                </text>
              ))}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/** Every node one place to the right of everything in its left half. */
function spread(rows: NodeRow[], roots: number[]): Map<number, { x: number; y: number }> {
  const out = new Map<number, { x: number; y: number }>();
  const seen = new Set<number>();
  let x = 0;
  const walk = (id: Value | undefined, y: number) => {
    if (typeof id !== "number" || !rows[id] || seen.has(id)) return;
    seen.add(id);
    walk(rows[id][1], y + 1);
    out.set(id, { x: x++, y });
    walk(rows[id][2], y + 1);
  };
  roots.forEach((r) => walk(r, 0));
  return out;
}

function TreeDrawing({ rows, before, tone, gave, names = {} }: { rows: NodeRow[]; before: NodeRow[]; tone: (id: number) => "now" | "open" | "at" | undefined; gave?: Record<string, Value>; names?: Record<number, string[]> }) {
  const children = new Set(rows.flatMap((n) => n.slice(1)).filter((x) => x !== null));
  const roots = rows.map((_, id) => id).filter((id) => !children.has(id));
  const spots = spread(rows, roots.length ? roots : [0]);
  const col = Math.max(46, ...rows.map((n) => width(text(n[0])) * 0.62 + 18));
  const under = Object.keys(names).length ? 16 : 0;
  const deep = 66 + under;
  const side = Math.max(34, ...rows.map((n) => width(text(n[0])) / 2 + 4));
  const at = (id: number): Drawn => ({ id, label: text(rows[id][0]), x: side + spots.get(id)!.x * col, y: 34 + spots.get(id)!.y * deep });
  const all = [...spots.keys()];
  const w = 2 * side + 12 + (all.length - 1) * col + (gave ? 30 : 0);
  const h = 34 + Math.max(...all.map((id) => spots.get(id)!.y)) * deep + R + 6 + under;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{ width: w, minWidth: Math.min(w, 300) }} aria-hidden>
      {all.map((id) =>
        rows[id].slice(1).map((to, k) => {
          if (typeof to !== "number" || !spots.has(to)) return null;
          const [a, b] = [at(id), at(to)];
          return <path key={`${id}-${k}`} className="il-arrow" data-hot={before[id] !== undefined && before[id][k + 1] !== to} d={`M${a.x} ${a.y}L${b.x} ${b.y}`} />;
        }),
      )}
      {all.map((id) => (
        <g key={id}>
          <Node n={at(id)} tone={tone(id)} note={gave && String(id) in gave ? text(gave[id]) : undefined} />
          {(names[id] ?? []).length > 0 && (
            <text className="il-at" x={at(id).x} y={at(id).y + R + 15}>
              {names[id].join(", ")}
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}

function Tree({ picture, recording, at }: { picture: NodesPicture; recording: LineRecording; at: number }) {
  const step = recording.steps[at];
  const calls = step.calls ?? [];
  const names: Record<number, string[]> = {};
  for (const p of picture.pointers) {
    const id = step.at?.[p];
    if (id !== undefined) (names[id] ??= []).push(p);
  }
  const rows = step.nodes ?? [];
  return (
    <div className="il-graph" tabIndex={0} role="img" aria-label={`A tree with ${rows.length} nodes${calls.length ? `. Open calls: ${calls.map((c) => text(rows[c][0])).join(", ")}` : ""}`}>
      <TreeDrawing
        rows={rows}
        before={at > 0 ? recording.steps[at - 1].nodes ?? [] : rows}
        gave={picture.visit ? step.gave : undefined}
        names={picture.pointers.length ? names : {}}
        tone={(id) => (calls[calls.length - 1] === id ? "now" : calls.includes(id) ? "open" : names[id] ? "at" : undefined)}
      />
      {picture.visit && (
        <div className="il-key">
          <span data-tone="now">working now</span>
          <span data-tone="open">waiting for an answer from below</span>
          <span data-tone="gave">its answer</span>
        </div>
      )}
    </div>
  );
}

export function NodesView({ picture, recording, at }: { picture: NodesPicture; recording: LineRecording; at: number }) {
  if (!recording.steps[at].nodes?.length) return <p className="il-empty">No node yet.</p>;
  return picture.shape === "list" ? <Chain picture={picture} recording={recording} at={at} /> : <Tree picture={picture} recording={recording} at={at} />;
}

/** A heapq list as the tree it stands for: the children of place i are at 2i + 1 and 2i + 2. */
export function HeapView({ name, now, before }: { name: string; now: Value | undefined; before: Value | undefined }) {
  const items = Array.isArray(now) ? now : [];
  const was = Array.isArray(before) ? before : items;
  const child = (k: number) => (k < items.length ? k : null);
  const rows: NodeRow[] = items.map((v, i) => [v, child(2 * i + 1), child(2 * i + 2)]);
  return (
    <div className="il-graph il-heap" tabIndex={0} role="img" aria-label={`${name}: ${items.map(text).join(", ") || "empty"}`}>
      <span className="il-name">{name}</span>
      {rows.length ? <TreeDrawing rows={rows} before={[]} tone={(id) => (id === 0 ? "now" : text(was[id]) !== text(items[id]) ? "at" : undefined)} /> : <span className="il-empty">empty</span>}
    </div>
  );
}

type Span = [number, number];
const spans = (v: Value | undefined): Span[] => (Array.isArray(v) ? v.filter((x): x is Span => Array.isArray(x) && typeof x[0] === "number" && typeof x[1] === "number") : []);

/** For each bar, the first line where it doesn't cover another one. */
function lanes(list: Span[]): number[] {
  const ends: number[] = [];
  const out: number[] = [];
  const order = list.map((_, i) => i).sort((i, j) => list[i][0] - list[j][0]);
  for (const i of order) {
    let k = ends.findIndex((e) => e <= list[i][0]);
    if (k < 0) k = ends.length;
    ends[k] = list[i][1];
    out[i] = k;
  }
  return out;
}

export function BarsView({ picture, recording, at }: { picture: BarsPicture; recording: LineRecording; at: number }) {
  const all = useMemo(() => recording.steps.flatMap((s) => picture.bars.flatMap((b) => spans(s.vars[b]))), [recording, picture]);
  const { vars } = recording.steps[at];
  if (!all.length) return <p className="il-empty">No bars yet.</p>;
  const [lo, hi] = [Math.min(...all.map((s) => s[0])), Math.max(...all.map((s) => s[1]))];
  const x = (v: number) => `${((v - lo) / (hi - lo || 1)) * 100}%`;
  const step = [1, 2, 5, 10, 15, 30, 60, 120, 240, 500, 1000].find((s) => (hi - lo) / s <= 10) ?? hi - lo;
  const ticks = Array.from({ length: Math.floor(hi / step) - Math.ceil(lo / step) + 1 }, (_, k) => (Math.ceil(lo / step) + k) * step);
  const [from, to] = picture.now ? [vars[picture.now[0]], vars[picture.now[1]]] : [];
  const moment = picture.at ? vars[picture.at] : undefined;
  return (
    <div className="il-bars">
      {picture.bars.map((name) => {
        const list = spans(vars[name]);
        const lane = lanes(list);
        const most = Math.max(1, ...recording.steps.map((s) => Math.max(0, ...lanes(spans(s.vars[name]))) + 1));
        return (
          <div key={name} className="il-track">
            <span className="il-name">{name}</span>
            <div style={{ height: most * 30 }}>
              {list.map(([a, b], k) => (
                <span key={k} className="il-bar" data-now={name === picture.bars[0] && a === from && b === to} style={{ left: x(a), width: `calc(${x(b)} - ${x(a)})`, top: lane[k] * 30 }}>
                  {(b - a) / (hi - lo || 1) >= 0.08 && (
                    <b>
                      {a}–{b}
                    </b>
                  )}
                </span>
              ))}
              {typeof moment === "number" && moment >= lo && moment <= hi && <i className="il-moment" style={{ left: x(moment) }} />}
            </div>
          </div>
        );
      })}
      <div className="il-ticks" aria-hidden>
        <span />
        <div>
          {ticks.map((t) => (
            <span key={t} style={{ left: x(t) }}>
              {t}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
