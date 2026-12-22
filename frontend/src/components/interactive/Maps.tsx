import { useId, useMemo } from "react";
import type { BitsPicture, ForestPicture, GraphPicture, GridPicture, LineRecording, NodesPicture, RingPicture, ShaftPicture, TriesPicture, Value } from "../../api/interactive";
import { Heads, Node, R, width } from "./Pictures";
import { text } from "./values";

/** Trees with any number of branches, maps of cells and graphs. */

const same = (a: Value | undefined, b: Value | undefined) => JSON.stringify(a) === JSON.stringify(b);

interface Twig {
  id: string;
  label: string;
  parent: string | null;
  tone?: "now" | "open" | "at";
  /** An answer, or the end of a word. */
  good?: boolean;
  hot?: boolean;
  names?: string[];
}

type Spots = Map<string, { x: number; y: number }>;

/** Leaves stand side by side, and every parent above the middle of its children. */
function layout(twigs: Array<Pick<Twig, "id" | "parent">>): Spots {
  const kids = new Map<string | null, string[]>();
  for (const t of twigs) kids.set(t.parent, [...(kids.get(t.parent) ?? []), t.id]);
  const out: Spots = new Map();
  let x = 0;
  const put = (id: string, y: number): number => {
    const mine = (kids.get(id) ?? []).map((k) => put(k, y + 1));
    const at = mine.length ? (mine[0] + mine[mine.length - 1]) / 2 : x++;
    out.set(id, { x: at, y });
    return at;
  };
  (kids.get(null) ?? []).forEach((r) => put(r, 0));
  return out;
}

const sizeOf = (spots: Spots) => ({ cols: Math.max(0, ...[...spots.values()].map((s) => s.x)) + 1, deep: Math.max(0, ...[...spots.values()].map((s) => s.y)) + 1 });

/** `room` is the most that any step of the run needs, so that the picture keeps its size. */
function Twigs({ twigs, spots, room, label, up }: { twigs: Twig[]; spots: Spots; room: { cols: number; deep: number; wide: number }; label: string; up?: boolean }) {
  const head = useId();
  const [col, row, under] = [room.wide + 10, up ? 80 : 64, up ? 24 : 6];
  const [w, h] = [room.cols * col, room.deep * row + under];
  const at = (id: string) => ({ x: (spots.get(id)!.x + 0.5) * col, y: spots.get(id)!.y * row + R + (up ? 22 : 4) });
  return (
    <div className="il-graph" tabIndex={0} role="img" aria-label={label}>
      <svg viewBox={`0 0 ${w} ${h}`} style={{ width: w, minWidth: Math.min(w, 460) }} aria-hidden>
        <Heads id={head} />
        {twigs.map((t) => {
          if (t.parent === null || !spots.has(t.parent)) return null;
          const [a, b] = [at(t.parent), at(t.id)];
          // Upwards, the arrow has to end at the edge of the parent.
          const d = up ? `M${b.x} ${b.y - R}L${a.x + (b.x - a.x) * 0.3} ${a.y + R + 2}` : `M${a.x} ${a.y}L${b.x} ${b.y}`;
          return <path key={t.id} className="il-arrow" data-hot={t.hot} d={d} markerEnd={up ? `url(#${head})` : undefined} />;
        })}
        {twigs.map((t) => (
          <g key={t.id} data-good={t.good}>
            <Node n={{ id: 0, label: t.label, ...at(t.id) }} tone={t.tone} />
            {!!t.names?.length && (
              <text className="il-at" x={at(t.id).x} y={t.parent === null ? at(t.id).y - R - 8 : at(t.id).y + R + 15}>
                {t.names.join(", ")}
              </text>
            )}
          </g>
        ))}
      </svg>
    </div>
  );
}

const steps = (v: Value | undefined): Value[] | null => (Array.isArray(v) ? v : typeof v === "string" ? [...v] : null);
const keyOf = (path: Value[]) => JSON.stringify(path);

/** Every value that the path has had so far is a node of the tree, under the path without its last choice. */
export function TriesView({ picture, recording, at }: { picture: TriesPicture; recording: LineRecording; at: number }) {
  const { order, born, spots, wide } = useMemo(() => {
    const order: Value[][] = [];
    const born = new Map<string, number>();
    recording.steps.forEach((s, n) => {
      const path = steps(s.vars[picture.path]);
      for (let k = 0; path && k <= path.length; k++) {
        const part = path.slice(0, k);
        if (!born.has(keyOf(part))) {
          born.set(keyOf(part), n);
          order.push(part);
        }
      }
    });
    const spots = layout(order.map((p) => ({ id: keyOf(p), parent: p.length ? keyOf(p.slice(0, -1)) : null })));
    return { order, born, spots, wide: Math.max(...order.map((p) => width(p.length ? text(p[p.length - 1]) : "start"))) };
  }, [recording, picture.path]);
  const { vars } = recording.steps[at];
  const here = steps(vars[picture.path]);
  const answers = new Set((picture.found && Array.isArray(vars[picture.found]) ? (vars[picture.found] as Value[]) : []).map((a) => keyOf(steps(a) ?? [])));
  const twigs = order
    .filter((p) => born.get(keyOf(p))! <= at)
    .map((p): Twig => {
      const open = !!here && p.length <= here.length && same(p, here.slice(0, p.length));
      return {
        id: keyOf(p),
        label: p.length ? text(p[p.length - 1]) : "start",
        parent: p.length ? keyOf(p.slice(0, -1)) : null,
        tone: open ? (p.length === here!.length ? "now" : "at") : undefined,
        hot: open,
        good: answers.has(keyOf(p)),
      };
    });
  if (!twigs.length) return <p className="il-empty">Nothing is chosen yet.</p>;
  return (
    <>
      <Twigs twigs={twigs} spots={spots} room={{ ...sizeOf(spots), wide }} label={`Choices tried so far: ${twigs.length - 1}. Now: ${here?.length ? here.map(text).join(", ") : "nothing chosen"}`} />
      <div className="il-key">
        <span data-tone="now">here now</span>
        <span>chosen on the way</span>
        {picture.found && <span data-tone="gave">an answer</span>}
      </div>
    </>
  );
}

export function TrieView({ picture, recording, at }: { picture: NodesPicture; recording: LineRecording; at: number }) {
  const branches = (nodes: Array<Array<Value | undefined>>) => {
    const parent = new Map<number, number>();
    nodes.forEach((n, id) => n.slice(2).forEach((k) => typeof k === "number" && parent.set(k, id)));
    return parent;
  };
  const { spots, wide } = useMemo(() => {
    const nodes = recording.steps[recording.steps.length - 1].nodes ?? [];
    const parent = branches(nodes);
    return { spots: layout(nodes.map((_, id) => ({ id: String(id), parent: parent.has(id) ? String(parent.get(id)) : null }))), wide: 2 * R + 4 };
  }, [recording]);
  const step = recording.steps[at];
  const nodes = step.nodes ?? [];
  const parent = branches(nodes);
  const before = at > 0 ? recording.steps[at - 1].nodes?.length ?? 0 : nodes.length;
  const calls = step.calls ?? [];
  const twigs = nodes.map((n, id): Twig => {
    const names = picture.pointers.filter((p) => step.at?.[p] === id);
    const word = String(n[0] ?? "");
    return {
      id: String(id),
      label: parent.has(id) ? word.slice(-1).replace(" ", "␣") : "root",
      parent: parent.has(id) ? String(parent.get(id)) : null,
      tone: names.length || calls[calls.length - 1] === id ? "now" : calls.includes(id) ? "at" : undefined,
      hot: id >= before,
      good: (n[1] as Value) === true,
    };
  });
  const words = nodes.filter((n) => (n[1] as Value) === true).map((n) => String(n[0]));
  return (
    <>
      <Twigs twigs={twigs} spots={spots} room={{ ...sizeOf(spots), wide }} label={`A trie with the words ${words.join(", ") || "none yet"}`} />
      <div className="il-key">
        <span data-tone="now">here now</span>
        <span data-tone="gave">{picture.value}</span>
      </div>
    </>
  );
}

const cellKey = (r: number, c: number) => `${r},${c}`;

/** The cells in a set, a queue or a dict, each with the number that belongs to it. */
function cellsIn(v: Value | undefined): Map<string, Value | undefined> {
  const out = new Map<string, Value | undefined>();
  if (Array.isArray(v)) {
    for (const x of v) if (Array.isArray(x) && typeof x[0] === "number" && typeof x[1] === "number") out.set(cellKey(x[0], x[1]), undefined);
  } else if (v && typeof v === "object") {
    for (const [k, x] of Object.entries(v)) {
      const m = /^\((\d+), (\d+)\)$/.exec(k);
      if (m) out.set(cellKey(Number(m[1]), Number(m[2])), x);
    }
  }
  return out;
}

export function GridView({ picture, recording, at }: { picture: GridPicture; recording: LineRecording; at: number }) {
  const { vars } = recording.steps[at];
  const rows = (Array.isArray(vars[picture.grid]) ? (vars[picture.grid] as Value[]) : []).map((r) => steps(r) ?? []);
  const was = at > 0 ? recording.steps[at - 1].vars : vars;
  const old = (r: number, c: number) => (Array.isArray(was[picture.grid]) ? steps((was[picture.grid] as Value[])[r])?.[c] : undefined);
  const seen = cellsIn(picture.seen ? vars[picture.seen] : undefined);
  const before = cellsIn(picture.seen ? was[picture.seen] : undefined);
  const waiting = cellsIn(picture.waiting ? vars[picture.waiting] : undefined);
  const corners = picture.corner && Array.isArray(vars[picture.corner]) ? (vars[picture.corner] as Value[]).map((r) => steps(r) ?? []) : null;
  // A table for two texts has one row and one column more than they have letters: the first stands for nothing.
  const heads = picture.heads?.map((name, side) => {
    const v = steps(vars[name]);
    const size = side ? Math.max(...rows.map((r) => r.length)) : rows.length;
    return Array.from({ length: size }, (_, k) => (v ? (size > v.length ? (k ? text(v[k - 1]) : "–") : text(v[k])) : String(k)));
  });
  const [r0, c0] = picture.at ? [vars[picture.at[0]], vars[picture.at[1]]] : [];
  if (!rows.length) return <p className="il-empty">No map yet.</p>;
  return (
    <div className="il-map" tabIndex={0}>
      <table>
        {heads && (
          <thead>
            <tr>
              <td className="il-off" />
              {heads[1].map((x, c) => (
                <th key={c} scope="col" data-at={c === c0}>
                  {x}
                </th>
              ))}
            </tr>
          </thead>
        )}
        <tbody>
          {rows.map((row, r) => (
            <tr key={r}>
              {heads && (
                <th scope="row" data-at={r === r0}>
                  {heads[0][r]}
                </th>
              )}
              {row.map((v, c) => {
                const key = cellKey(r, c);
                const number = seen.get(key);
                const sign = v === "." ? "" : text(v);
                return (
                  <td
                    key={c}
                    aria-label={v === "#" ? "wall" : undefined}
                    data-wall={v === "#"}
                    data-seen={seen.has(key)}
                    data-waiting={waiting.has(key)}
                    data-at={r === r0 && c === c0}
                    data-hot={(seen.has(key) && !before.has(key)) || (old(r, c) !== undefined && !same(old(r, c), v))}
                  >
                    {v === "#" ? null : number !== undefined ? <b>{text(number)}</b> : sign}
                    {number !== undefined && sign && <i>{sign}</i>}
                    {corners && v !== "#" && <i>{text(corners[r]?.[c])}</i>}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="il-key">
        {picture.at && <span data-tone="now">here now</span>}
        {picture.waiting && <span data-tone="open">waiting</span>}
        {picture.seen && <span data-tone="seen">seen</span>}
      </div>
    </div>
  );
}

type Edge = { a: string; b: string; w?: Value };

function edgesIn(v: Value | undefined): Edge[] {
  if (Array.isArray(v)) return v.flatMap((e) => (Array.isArray(e) && e.length > 1 ? [{ a: text(e[0]), b: text(e[1]), w: e[2] }] : []));
  if (!v || typeof v !== "object") return [];
  return Object.entries(v).flatMap(([a, next]) =>
    Array.isArray(next)
      ? next.map((x) => (Array.isArray(x) ? { a, b: text(x[0]), w: x[1] } : { a, b: text(x) }))
      : next && typeof next === "object"
        ? Object.entries(next).map(([b, w]) => ({ a, b, w }))
        : [],
  );
}

const membersIn = (v: Value | undefined): Set<string> => new Set(Array.isArray(v) ? v.map((x) => text(x)) : v && typeof v === "object" ? Object.keys(v) : []);

export function GraphView({ picture, recording, at }: { picture: GraphPicture; recording: LineRecording; at: number }) {
  const head = useId();
  const { vars } = recording.steps[at];
  const all = useMemo(() => {
    const names = new Set<string>();
    for (const s of recording.steps) for (const e of edgesIn(s.vars[picture.edges])) names.add(e.a).add(e.b);
    return Object.entries(picture.spots).filter(([n]) => names.has(n));
  }, [recording, picture]);
  const was = at > 0 ? recording.steps[at - 1].vars : vars;
  const wide = Math.max(...all.map(([n]) => width(n)));
  const [col, row] = [wide + 52, 84];
  const place = (n: string) => ({ x: picture.spots[n][0] * col + wide / 2 + 6, y: picture.spots[n][1] * row + R + 16 });
  if (!all.length) return <p className="il-empty">No edges yet.</p>;
  const [w, h] = [Math.max(...all.map(([n]) => place(n).x)) + wide / 2 + 34, Math.max(...all.map(([n]) => place(n).y)) + R + 8];
  const key = (e: Edge) => (picture.directed || e.a < e.b ? `${e.a}|${e.b}` : `${e.b}|${e.a}`);
  const edges = [...new Map(edgesIn(vars[picture.edges]).filter((e) => picture.spots[e.a] && picture.spots[e.b]).map((e) => [key(e), e])).entries()];
  const old = new Set(edgesIn(was[picture.edges]).map(key));
  const chosen = new Set(edgesIn(picture.chosen ? vars[picture.chosen] : undefined).map(key));
  const seen = membersIn(picture.seen ? vars[picture.seen] : undefined);
  const now = picture.at ? vars[picture.at] : undefined;
  const values = picture.values ? vars[picture.values] : undefined;
  const value = (n: string) => (Array.isArray(values) ? values[Number(n)] : values && typeof values === "object" ? values[n] : undefined);
  return (
    <div className="il-graph" tabIndex={0} role="img" aria-label={edges.map(([, e]) => `${e.a} ${picture.directed ? "leads to" : "is joined to"} ${e.b}${e.w !== undefined ? `, ${text(e.w)}` : ""}`).join(". ")}>
      <svg viewBox={`0 0 ${w} ${h}`} style={{ width: w, minWidth: Math.min(w, 420) }} aria-hidden>
        <Heads id={head} />
        {edges.map(([k, e]) => {
          const [a, b] = [place(e.a), place(e.b)];
          // From edge to edge of the two nodes, however wide they are.
          const [dx, dy] = [b.x - a.x, b.y - a.y];
          const cut = (n: string) => Math.min(Math.abs(dx) > 0 ? (width(n) / 2 + 2) / Math.abs(dx) : 1, Math.abs(dy) > 0 ? (R + 2) / Math.abs(dy) : 1);
          const [p, q] = [cut(e.a), 1 - cut(e.b)];
          return (
            <g key={k}>
              <path className="il-arrow" data-hot={at > 0 && !old.has(k)} data-chosen={chosen.has(k)} d={`M${a.x + dx * p} ${a.y + dy * p}L${a.x + dx * q} ${a.y + dy * q}`} markerEnd={picture.directed ? `url(#${head})` : undefined} />
              {e.w !== undefined && (
                <text className="il-weight" x={a.x + dx * 0.5} y={a.y + dy * 0.5} dy="0.35em">
                  {text(e.w)}
                </text>
              )}
            </g>
          );
        })}
        {all.map(([n]) => (
          <g key={n} data-seen={seen.has(n)}>
            <Node n={{ id: 0, label: n, ...place(n) }} tone={text(now) === n ? "now" : undefined} note={value(n) === undefined ? undefined : text(value(n))} />
          </g>
        ))}
      </svg>
      <div className="il-key">
        {picture.at && <span data-tone="now">here now</span>}
        {picture.seen && picture.seen !== picture.values && <span data-tone="seen">{picture.seen}</span>}
        {picture.values && <span data-tone="gave">{picture.values}</span>}
      </div>
    </div>
  );
}

const parentsIn = (v: Value | undefined): Array<[string, string]> => (Array.isArray(v) ? v.map((p, k) => [String(k), text(p)]) : v && typeof v === "object" ? Object.entries(v).map(([k, p]) => [k, text(p)]) : []);

export function ForestView({ picture, recording, at }: { picture: ForestPicture; recording: LineRecording; at: number }) {
  const { room, moments } = useMemo(() => {
    const moments = recording.steps.map((s) => layout(parentsIn(s.vars[picture.parent]).map(([id, p]) => ({ id, parent: p === id ? null : p }))));
    const sizes = moments.map(sizeOf);
    const wide = Math.max(...recording.steps.flatMap((s) => parentsIn(s.vars[picture.parent]).map(([id]) => width(id))), 2 * R);
    return { moments, room: { cols: Math.max(...sizes.map((s) => s.cols)), deep: Math.max(...sizes.map((s) => s.deep)), wide } };
  }, [recording, picture.parent]);
  const { vars } = recording.steps[at];
  const spots = moments[at];
  const old = new Map(parentsIn(at > 0 ? recording.steps[at - 1].vars[picture.parent] : undefined));
  const twigs = parentsIn(vars[picture.parent])
    .filter(([id]) => spots.has(id)) // a loop has no captain and no place in a tree
    .map(([id, p]): Twig => {
      const names = picture.pointers.filter((x) => vars[x] !== undefined && text(vars[x]) === id);
      return { id, label: id, parent: p === id ? null : p, tone: names.length ? "now" : p === id ? "at" : undefined, hot: old.has(id) && old.get(id) !== p, names };
    });
  if (!twigs.length) return <p className="il-empty">Nobody is here yet.</p>;
  return (
    <>
      <Twigs up twigs={twigs} spots={spots} room={room} label={twigs.map((t) => (t.parent === null ? `${t.label} points to itself` : `${t.label} points to ${t.parent}`)).join(", ")} />
      <div className="il-key">
        <span>points to itself</span>
        {picture.pointers.length > 0 && <span data-tone="now">looked at now</span>}
      </div>
    </>
  );
}

export function BitsView({ picture, recording, at }: { picture: BitsPicture; recording: LineRecording; at: number }) {
  const { vars } = recording.steps[at];
  const was = at > 0 ? recording.steps[at - 1].vars : vars;
  const places = Array.from({ length: picture.width }, (_, k) => picture.width - 1 - k);
  const on = (v: Value | undefined, k: number) => typeof v === "number" && Math.floor(v / 2 ** k) % 2 !== 0;
  return (
    <div className="il-map il-bits" tabIndex={0}>
      <table>
        <thead>
          <tr>
            <td className="il-off" />
            {places.map((k, i) => (
              <th key={k} scope="col">
                {picture.labels[i] ?? 2 ** k}
              </th>
            ))}
            <td className="il-off" />
          </tr>
        </thead>
        <tbody>
          {picture.bits.map((name) => (
            <tr key={name}>
              <th scope="row">
                <code>{name}</code>
              </th>
              {places.map((k) => (
                <td key={k} data-seen={on(vars[name], k)} data-hot={typeof was[name] === "number" && on(was[name], k) !== on(vars[name], k)}>
                  {typeof vars[name] === "number" ? (on(vars[name], k) ? 1 : 0) : ""}
                </td>
              ))}
              <td className="il-off">{typeof vars[name] === "number" ? <b>= {text(vars[name])}</b> : null}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const RING = { r: 92, x: 190, y: 128 };

export function RingView({ picture, recording, at }: { picture: RingPicture; recording: LineRecording; at: number }) {
  const { vars } = recording.steps[at];
  const all = vars[picture.points];
  const points = (Array.isArray(all) ? all : []).flatMap((p) => (Array.isArray(p) && typeof p[0] === "number" ? [{ at: p[0], name: text(p[1]) }] : []));
  const taken = picture.chosen ? vars[picture.chosen] : undefined;
  const chosen = new Set(Array.isArray(taken) ? taken.map((t) => text(t)) : []);
  const place = picture.at && typeof vars[picture.at] === "number" ? (vars[picture.at] as number) : null;
  const angle = (v: number) => (2 * Math.PI * v) / picture.size;
  const spot = (v: number, r: number) => ({ x: RING.x + r * Math.sin(angle(v)), y: RING.y - r * Math.cos(angle(v)) });
  const names = (k: number) => picture.pointers.filter((n) => vars[n] === k);
  const first = picture.pointers.map((n) => vars[n]).find((v): v is number => typeof v === "number" && v >= 0 && v < points.length);
  const way = () => {
    if (place === null || first === undefined) return null;
    const turn = (points[first].at - place + picture.size) % picture.size;
    if (turn === 0) return null;
    const [a, b] = [spot(place, RING.r), spot(points[first].at, RING.r)];
    return <path className="il-ring-way" d={`M${a.x} ${a.y} A${RING.r} ${RING.r} 0 ${turn * 2 > picture.size ? 1 : 0} 1 ${b.x} ${b.y}`} />;
  };
  const label = points.map((p) => `${p.name} at ${p.at}`).join(", ") + (place === null ? "" : `. You start at ${place}`);
  return (
    <div className="il-ring" tabIndex={0}>
      <svg viewBox="0 0 380 256" role="img" aria-label={label}>
        <circle className="il-ring-line" cx={RING.x} cy={RING.y} r={RING.r} />
        {way()}
        <text className="il-ring-hint" x={RING.x} y={RING.y - 3}>
          clockwise
        </text>
        <text className="il-ring-hint" x={RING.x} y={RING.y + 14}>
          0 to {picture.size}
        </text>
        {points.map((p, k) => {
          const dot = spot(p.at, RING.r);
          const word = spot(p.at, RING.r + 15 + 8 * Math.abs(Math.cos(angle(p.at)))); // words are wide, so they need more room above and below
          const side = Math.sin(angle(p.at));
          const here = names(k);
          return (
            <g key={k} data-now={here.length > 0} data-chosen={chosen.has(p.name)}>
              <circle className="il-ring-dot" cx={dot.x} cy={dot.y} r={8} />
              <text className="il-ring-name" x={word.x} y={word.y + 4} textAnchor={side > 0.25 ? "start" : side < -0.25 ? "end" : "middle"}>
                {p.name}
                <tspan className="il-ring-at"> {p.at}</tspan>
                {here.length > 0 && <tspan className="il-ring-pointer"> {here.join(", ")}</tspan>}
              </text>
            </g>
          );
        })}
        {place !== null && (
          <g>
            <rect className="il-ring-key" x={spot(place, RING.r).x - 6} y={spot(place, RING.r).y - 6} width={12} height={12} transform={`rotate(45 ${spot(place, RING.r).x} ${spot(place, RING.r).y})`} />
            <text className="il-ring-start" x={spot(place, RING.r - 26).x} y={spot(place, RING.r - 26).y + 4}>
              {place}
            </text>
          </g>
        )}
      </svg>
      <div className="il-key">
        {place !== null && <span data-tone="start">you start here</span>}
        {picture.pointers.length > 0 && <span data-tone="now">looked at now</span>}
        {picture.chosen && <span data-tone="good">taken</span>}
      </div>
    </div>
  );
}

const FLOOR = { h: 26, x: 64, w: 58 };

export function ShaftView({ picture, recording, at }: { picture: ShaftPicture; recording: LineRecording; at: number }) {
  const { vars } = recording.steps[at];
  const floorsIn = (name: string | null) => {
    const v = name ? vars[name] : undefined;
    return Array.isArray(v) ? v.filter((f): f is number => typeof f === "number") : [];
  };
  const stops = new Set(floorsIn(picture.stops));
  const visited = floorsIn(picture.visited);
  const here = typeof vars[picture.at] === "number" ? (vars[picture.at] as number) : null;
  const up = picture.up ? vars[picture.up] : undefined;
  const top = (f: number) => (picture.floors - 1 - f) * FLOOR.h + 6;
  const label = `${here === null ? "" : `The lift is at floor ${here}${up === undefined ? "" : up ? ", going up" : ", going down"}. `}${stops.size ? `It still has to stop at ${[...stops].join(", ")}.` : "Nobody is waiting."}`;
  return (
    <div className="il-shaft" tabIndex={0}>
      <svg viewBox={`0 0 260 ${picture.floors * FLOOR.h + 12}`} role="img" aria-label={label}>
        <rect className="il-shaft-wall" x={FLOOR.x} y={6} width={FLOOR.w} height={picture.floors * FLOOR.h} />
        {Array.from({ length: picture.floors }, (_, f) => {
          const middle = top(f) + FLOOR.h / 2;
          const order = visited.flatMap((v, k) => (v === f ? [k + 1] : []));
          return (
            <g key={f} data-waiting={stops.has(f)}>
              <path className="il-shaft-floor" d={`M${FLOOR.x} ${top(f) + FLOOR.h}h${FLOOR.w}`} />
              <text className="il-shaft-number" x={26} y={middle + 4}>
                {f}
              </text>
              <circle className="il-shaft-button" cx={46} cy={middle} r={5.5} />
              {order.length > 0 && (
                <text className="il-shaft-order" x={FLOOR.x + FLOOR.w + 14} y={middle + 4}>
                  stop {order.join(", ")}
                </text>
              )}
            </g>
          );
        })}
        {here !== null && (
          <g className="il-shaft-car" style={{ transform: `translateY(${top(here)}px)` }}>
            <rect x={FLOOR.x + 8} y={2} width={FLOOR.w - 16} height={FLOOR.h - 4} rx={3} />
            {typeof up === "boolean" && <path d={up ? `M${FLOOR.x + FLOOR.w / 2 - 6} 16l6 -7l6 7` : `M${FLOOR.x + FLOOR.w / 2 - 6} 10l6 7l6 -7`} />}
          </g>
        )}
      </svg>
      <div className="il-key">
        <span data-tone="now">the lift</span>
        <span data-tone="waits">still has to stop here</span>
      </div>
    </div>
  );
}
