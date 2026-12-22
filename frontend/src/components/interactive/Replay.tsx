import { Fragment, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ArrowLeft, ArrowRight, CornerDownLeft, RotateCcw } from "lucide-react";
import type { CallRecording, CallsPicture, LessonExample, LineRecording, LineStep, NodesPicture, Picture, Question, RowPicture, Value } from "../../api/interactive";
import { renderInline } from "../../utils/markdown";
import { LitCode } from "../build/LitCode";
import { Choices } from "./Choices";
import { BitsView, ForestView, GraphView, GridView, RingView, ShaftView, TrieView, TriesView } from "./Maps";
import { BarsView, HeapView, NodesView } from "./Pictures";
import { text } from "./values";

const isDict = (v: Value | undefined): v is Record<string, Value> => !!v && typeof v === "object" && !Array.isArray(v);

type LinePicture = Exclude<Picture, CallsPicture>;

const namesIn = (p: LinePicture): string[] => {
  const some = (xs: Array<string | null>) => xs.filter((x): x is string => !!x);
  if (p.kind === "row") return [p.row, ...(p.window ?? []), ...p.pointers, ...p.lists, ...p.heaps, ...p.numbers, ...some([p.counts, p.stack])];
  if (p.kind === "bars") return [...p.bars, ...(p.now ?? []), ...p.lists, ...p.numbers, ...some([p.at])];
  const state = [...p.lists, ...p.numbers];
  if (p.kind === "tries") return [p.path, ...some([p.found]), ...state];
  if (p.kind === "grid") return [p.grid, ...(p.at ?? []), ...some([p.seen, p.waiting, p.corner]), ...state];
  if (p.kind === "graph") return [p.edges, ...some([p.at, p.seen, p.values, p.chosen]), ...state];
  if (p.kind === "forest") return [p.parent, ...p.pointers, ...state];
  if (p.kind === "bits") return [...p.bits, ...state];
  if (p.kind === "shaft") return [p.at, p.stops, ...some([p.up, p.visited]), ...state];
  return [...p.pointers, ...state];
};

function Drawing({ picture, recording, at }: { picture: Exclude<LinePicture, RowPicture>; recording: LineRecording; at: number }) {
  switch (picture.kind) {
    case "nodes":
      return picture.shape === "trie" ? <TrieView picture={picture} recording={recording} at={at} /> : <NodesView picture={picture} recording={recording} at={at} />;
    case "bars":
      return <BarsView picture={picture} recording={recording} at={at} />;
    case "tries":
      return <TriesView picture={picture} recording={recording} at={at} />;
    case "grid":
      return <GridView picture={picture} recording={recording} at={at} />;
    case "graph":
      return <GraphView picture={picture} recording={recording} at={at} />;
    case "forest":
      return <ForestView picture={picture} recording={recording} at={at} />;
    case "bits":
      return <BitsView picture={picture} recording={recording} at={at} />;
    case "ring":
      return <RingView picture={picture} recording={recording} at={at} />;
    case "shaft":
      return <ShaftView picture={picture} recording={recording} at={at} />;
  }
}

/** What the nodes of a step look like, to see whether anything moved. */
const shapeOf = (p: NodesPicture, s: LineStep) => JSON.stringify([s.nodes, s.calls, s.gave, p.pointers.map((x) => s.at?.[x]), [...p.lists, ...p.numbers].map((x) => s.vars[x])]);

interface ReplayProps {
  title: string;
  code: string;
  picture: Picture;
  recording: LineRecording | CallRecording;
  says?: Record<string, string>;
  ask?: Question | null;
  askAt?: number | null;
  /** The learner's own run: what went wrong first, in words. */
  wrongSay?: string;
  /** Where to open. */
  at?: number;
  head?: ReactNode;
}

/** The lesson's own example, recorded on the server. */
export function ExampleReplay({ example }: { example: LessonExample }) {
  return (
    <Replay
      title={example.title}
      code={example.code}
      picture={example.picture}
      recording={example.recording}
      says={example.says}
      ask={example.ask}
      askAt={example.askAt}
      head={<span className="il-tag">Example, only to watch</span>}
    />
  );
}

/** A run of some Python, one step at a time: the picture, what just happened, and the line that did it. */
export function Replay({ title, code, picture, recording, says = {}, ask, askAt, wrongSay, at = 0, head }: ReplayProps) {
  const [i, setI] = useState(at);
  const [picked, setPicked] = useState<number | null>(null);
  const lines = useMemo(() => code.split("\n"), [code]);
  const rows = picture.kind !== "calls" ? (recording as LineRecording).steps : null;
  const events = picture.kind === "calls" ? (recording as CallRecording).events : null;
  const count = (rows ?? events)!.length;
  useEffect(() => setI(Math.min(at, Math.max(0, count - 1))), [recording, at, count]);

  // Steps where something in the picture moves. The lines between them only check or loop.
  const stops = useMemo(() => {
    if (picture.kind === "calls" || !rows) return null;
    if (picture.kind === "nodes") {
      let shown = "";
      return rows.flatMap((s, n) => {
        const now = shapeOf(picture, s);
        const empty = !!picture.visit && s.vars[picture.visit] === null; // a call on no node: there is nothing to see
        const stop = n === rows.length - 1 || n === askAt || (!empty && now !== shown);
        if (!empty) shown = now;
        return stop ? [n] : [];
      });
    }
    const drawn = new Set(namesIn(picture));
    return rows.flatMap((s, n) => (n === rows.length - 1 || n === askAt || s.changed.some((c) => drawn.has(c)) ? [n] : []));
  }, [picture, rows, askAt]);

  if (!count) {
    return recording.error ? <p className="il-stopped">This run stopped before anything happened: {recording.error}</p> : null;
  }
  const n = Math.min(i, count - 1);
  const line = (rows ? rows[n].line : events![n].line) ?? null;
  const source = line ? lines[line - 1] ?? "" : "";
  const said = Object.entries(says).find(([piece]) => source.includes(piece))?.[1];
  const asking = !!ask && askAt === n;
  const waiting = asking && picked === null;
  const last = n === count - 1;
  const wrong = rows ? (recording as LineRecording).wrong : null;
  const nextStop = stops?.find((s) => s > n) ?? n + 1;

  return (
    <section className="il-replay" aria-label={title}>
      <header>
        <strong>{title}</strong>
        {head}
      </header>
      {rows ? (
        <LineView picture={picture as LinePicture} recording={recording as LineRecording} at={n} />
      ) : (
        <CallsView picture={picture as CallsPicture} recording={recording as CallRecording} at={n} />
      )}
      <div className="il-say" aria-live="polite">
        {waiting ? (
          <p>Your turn to think. Answer before you go on.</p>
        ) : (
          <>
            {wrongSay && wrong === n && <p className="il-wrong">{renderInline(wrongSay)}</p>}
            {said && <p>{renderInline(said)}</p>}
            <p className="il-fact">{rows ? <LineFact picture={picture as LinePicture} recording={recording as LineRecording} at={n} source={source} /> : <CallFact picture={picture as CallsPicture} recording={recording as CallRecording} at={n} />}</p>
          </>
        )}
        {last && recording.error && <p className="il-wrong">The run stopped here: {recording.error}</p>}
      </div>
      {asking && <Choices question={ask!} picked={picked} onPick={setPicked} />}
      <LitCode code={code} lit={line ? [line] : []} label="The code, with the line that just ran" />
      <div className="il-controls">
        <button className="btn-secondary ex-btn" onClick={() => setI(0)} disabled={n === 0} aria-label="Start again">
          <RotateCcw size={14} aria-hidden />
        </button>
        <button className="btn-secondary ex-btn" onClick={() => setI(stops ? [...stops].reverse().find((s) => s < n) ?? 0 : n - 1)} disabled={n === 0}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <button className="btn-primary ex-btn" onClick={() => setI(Math.min(nextStop, count - 1))} disabled={last || waiting}>
          {stops ? "Next change" : "Next"} <ArrowRight size={14} aria-hidden />
        </button>
        {stops && (
          <button className="btn-secondary ex-btn" onClick={() => setI(n + 1)} disabled={last || waiting}>
            One line <CornerDownLeft size={14} aria-hidden />
          </button>
        )}
        <input type="range" min={0} max={count - 1} value={n} onChange={(e) => setI(Number(e.target.value))} aria-label="Step" aria-valuetext={`Step ${n + 1} of ${count}`} />
        <span className="il-count">
          {n + 1} / {count}
        </span>
      </div>
    </section>
  );
}

function LineFact({ picture, recording, at, source }: { picture: LinePicture; recording: LineRecording; at: number; source: string }) {
  const { vars, changed } = recording.steps[at];
  const before = at > 0 ? recording.steps[at - 1].vars : {};
  const parts = at === 0 ? [] : changed.filter((c) => (!(c in before) || text(vars[c]) !== text(before[c])) && (!Array.isArray(vars[c]) || (vars[c] as Value[]).length <= 8)).slice(0, 3);
  if (at === recording.steps.length - 1 && !recording.error) {
    return (
      <>
        The function returns <b>{text(recording.value)}</b>.
      </>
    );
  }
  if (at === 0) return <>The run starts here.</>;
  if (picture.kind === "nodes") {
    const fact = nodeFact(picture, recording.steps[at - 1], recording.steps[at]);
    if (fact) return <>{fact}</>;
  }
  if (!parts.length) return <>This line ran: {renderInline(`\`${source.replace(/\s+#.*$/, "").trim()}\``)}. Nothing in the picture changed.</>;
  return (
    <>
      {parts.map((name, k) => {
        const now = vars[name];
        const was = before[name];
        if (picture.kind === "grid" && name === picture.grid && Array.isArray(now) && Array.isArray(was)) {
          // The box that was written, and not the whole table again.
          const boxes = now.flatMap((row, r) => (Array.isArray(row) ? row.flatMap((v, c) => (text((was[r] as Value[] | undefined)?.[c]) !== text(v) ? [[r, c, v] as const] : [])) : []));
          if (boxes.length === 1) {
            const [r, c, v] = boxes[0];
            return (
              <span key={name}>
                {k > 0 && " "}
                <code>
                  {name}[{r}][{c}]
                </code>{" "}
                is now <b>{text(v)}</b>.
              </span>
            );
          }
        }
        const keys = isDict(now) ? [...new Set([...Object.keys(isDict(was) ? was : {}), ...Object.keys(now)])].filter((x) => (isDict(was) ? was[x] : undefined) !== now[x]) : null;
        return (
          <span key={name}>
            {k > 0 && " "}
            {keys ? (
              <>
                <code>{name}</code>: {keys.length ? keys.map((x) => (isDict(now) && x in now ? `${x} is now ${text(now[x])}` : `${x} is gone`)).join(", ") : "empty"}.
              </>
            ) : (
              <>
                <code>{name}</code> {was === undefined ? "is" : "is now"} <b>{text(now)}</b>.
              </>
            )}
          </span>
        );
      })}
    </>
  );
}

/** What moved among the nodes: an arrow, a call or an answer. */
function nodeFact(picture: NodesPicture, before: LineStep, now: LineStep): ReactNode {
  const nodes = now.nodes ?? [];
  if (picture.shape === "trie") {
    const fresh = nodes[before.nodes?.length ?? nodes.length];
    if (fresh) return <>A new node, for <b>{text(fresh[0])}</b>.</>;
    const ended = nodes.find((n, id) => before.nodes?.[id] && before.nodes[id][1] !== n[1]);
    if (ended) return <>A word now ends here: <b>{text(ended[0])}</b>.</>;
    return null;
  }
  const name = (id: Value | undefined) => (typeof id === "number" ? text(nodes[id][0]) : "None");
  const moved = nodes.flatMap((n, id) => picture.links.flatMap((link, k) => (before.nodes?.[id] && before.nodes[id][k + 1] !== n[k + 1] ? [{ id, link, to: n[k + 1] }] : [])));
  if (moved.length) {
    return moved.slice(0, 2).map((m) => (
      <span key={`${m.id}${m.link}`}>
        <code>{m.link}</code> of {name(m.id)} now points to <b>{name(m.to)}</b>.{" "}
      </span>
    ));
  }
  const answered = Object.keys(now.gave ?? {}).filter((id) => !(id in (before.gave ?? {})));
  if (answered.length) {
    return (
      <>
        The call on {name(Number(answered[0]))} is done. It gives back <b>{text(now.gave![answered[0]])}</b>.
      </>
    );
  }
  const [was, is] = [before.calls ?? [], now.calls ?? []];
  if (is.length > was.length) {
    return (
      <>
        A new call starts, on <b>{name(is[is.length - 1])}</b>.{is.length > 1 && ` ${name(is[is.length - 2])} waits for it.`}
      </>
    );
  }
  return null;
}

/** The picture itself, and the lists and numbers under it. */
function LineView({ picture, recording, at }: { picture: LinePicture; recording: LineRecording; at: number }) {
  const { vars, changed } = recording.steps[at];
  const missing = useMemo(() => {
    const seen = new Set(recording.steps.flatMap((s) => Object.keys(s.vars)));
    return picture.kind === "row" ? [] : namesIn(picture).filter((name) => !seen.has(name));
  }, [recording, picture]);
  if (picture.kind === "row") return <RowView picture={picture} recording={recording} at={at} />;
  if (missing.length && (picture.kind !== "nodes" || !recording.steps[at].nodes?.length)) return <Vars missing={missing} vars={vars} changed={changed} />;
  // A name that points to no node has nowhere to stand in the picture.
  const nowhere = picture.kind === "nodes" ? picture.pointers.filter((p) => p in vars && vars[p] === null) : [];
  return (
    <div>
      <Drawing picture={picture} recording={recording} at={at} />
      <State lists={picture.lists} numbers={[...nowhere, ...picture.numbers]} vars={vars} changed={changed} />
    </div>
  );
}

/** The learner used other names than the picture knows: show the variables as they are. */
function Vars({ missing, vars, changed }: { missing: string[]; vars: Record<string, Value>; changed: string[] }) {
  return (
    <div className="il-vars">
      {missing.length > 0 && (
        <p>
          The picture looks for {missing.map((m, k) => (
            <span key={m}>
              {k > 0 && " and "}
              <code>{m}</code>
            </span>
          ))}
          , and your code uses other names. Here are its variables:
        </p>
      )}
      <dl>
        {Object.entries(vars).map(([k, v]) => (
          <div key={k} data-hot={changed.includes(k)}>
            <dt>{k}</dt>
            <dd>{text(v)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function State({ stack = null, lists, counts = null, numbers, vars, changed }: { stack?: string | null; lists: string[]; counts?: string | null; numbers: string[]; vars: Record<string, Value>; changed: string[] }) {
  const chips = counts ? vars[counts] : undefined;
  const strips = [...(stack ? [stack] : []), ...lists];
  if (!strips.length && !counts && !numbers.length) return null;
  return (
    <div className="il-state">
      {strips.map((name) => {
        const v = vars[name];
        return (
          <div key={name} className="il-counts" data-hot={changed.includes(name)}>
            <span className="il-name">{name}</span>
            {Array.isArray(v) && v.length ? (
              <>
                {v.map((x, k) => (
                  <span key={k} className="il-chip" data-square>
                    {text(x)}
                  </span>
                ))}
                {name === stack && <span className="il-empty">← top</span>}
              </>
            ) : (
              <span className="il-empty">empty</span>
            )}
          </div>
        );
      })}
      {counts && (
        <div className="il-counts" data-hot={changed.includes(counts)}>
          <span className="il-name">{counts}</span>
          {isDict(chips) && Object.keys(chips).length ? (
            Object.entries(chips).map(([k, v]) => (
              <span key={k} className="il-chip" data-zero={v === 0}>
                {k} <b>{text(v)}</b>
              </span>
            ))
          ) : (
            <span className="il-empty">empty</span>
          )}
        </div>
      )}
      {numbers.map((name) => (
        <div key={name} className="il-number" data-hot={changed.includes(name)}>
          <span className="il-name">{name}</span>
          <b>{text(vars[name])}</b>
        </div>
      ))}
    </div>
  );
}

function RowView({ picture, recording, at }: { picture: RowPicture; recording: LineRecording; at: number }) {
  const { vars, changed } = recording.steps[at];
  const [lo, hi] = picture.window ?? [null, null];
  const marks = useMemo(() => [...(picture.window ?? []), ...picture.pointers], [picture]);
  const missing = useMemo(() => {
    const seen = new Set(recording.steps.flatMap((s) => Object.keys(s.vars)));
    return [picture.row, ...marks].filter((name) => !seen.has(name));
  }, [recording, picture, marks]);
  const box = useRef<HTMLDivElement>(null);
  const last = marks.length ? vars[picture.window ? picture.window[1] : marks[0]] : undefined;
  useEffect(() => {
    // Only the row scrolls, never the lesson around it.
    const cell = typeof last === "number" ? (box.current?.children[0]?.children[last] as HTMLElement | undefined) : undefined;
    const el = box.current;
    if (!el || !cell) return;
    if (cell.offsetLeft + cell.offsetWidth > el.scrollLeft + el.clientWidth || cell.offsetLeft < el.scrollLeft) el.scrollTo({ left: cell.offsetLeft - el.clientWidth / 2 });
  }, [last]);

  const longest = useMemo(() => Math.max(0, ...recording.steps.map((s) => { const v = s.vars[picture.row]; return Array.isArray(v) || typeof v === "string" ? v.length : 0; })), [recording, picture.row]);
  const row = vars[picture.row];
  if (missing.length || !(Array.isArray(row) || typeof row === "string")) {
    return (
      <Vars missing={missing} vars={vars} changed={changed} />
    );
  }
  const cells: Value[] = typeof row === "string" ? [...row] : row;
  const left = lo ? vars[lo] : undefined;
  const right = hi ? vars[hi] : undefined;
  const end = typeof right === "number" ? (picture.halfOpen ? right - 1 : right) : undefined;
  const inside = (k: number) => typeof left === "number" && end !== undefined && k >= left && k <= end;
  const under = (k: number) => (
    <span className="il-ptr">
      {marks.filter((m) => vars[m] === k).map((m) => (
        <b key={m} data-hot={changed.includes(m)}>
          {m}
        </b>
      ))}
    </span>
  );
  return (
    <div className="il-row-view">
      <div className="il-row" ref={box} tabIndex={0} role="group" aria-label={`${picture.row}. ${marks.map((m) => `${m} is ${text(vars[m])}`).join(", ")}`}>
        <ol>
          {cells.map((c, k) => (
            <li key={k} data-in={inside(k)} data-first={inside(k) && k === left} data-last={inside(k) && k === end} data-at={!picture.window && marks.some((m) => vars[m] === k)}>
              {picture.indexes && <span className="il-index">{k}</span>}
              <span className="il-slot">
                <span className="il-cell">{text(c)}</span>
              </span>
              {marks.length > 0 && under(k)}
            </li>
          ))}
          {picture.indexes &&
            Array.from({ length: longest - cells.length }, (_, n) => cells.length + n).map((k) => (
              <li key={k} data-empty data-at={marks.some((m) => vars[m] === k)}>
                <span className="il-index">{k}</span>
                <span className="il-slot">
                  <span className="il-cell">&nbsp;</span>
                </span>
                {marks.length > 0 && under(k)}
              </li>
            ))}
          {/* An index may stand one past the last cell. */}
          {picture.halfOpen && (
            <li className="il-past" aria-hidden>
              <span className="il-slot">
                <span className="il-cell">end</span>
              </span>
              {under(cells.length)}
            </li>
          )}
        </ol>
      </div>
      {picture.heaps.length > 0 && (
        <div className="il-heaps">
          {picture.heaps.map((h) => (
            <HeapView key={h} name={h} now={vars[h]} before={at > 0 ? recording.steps[at - 1].vars[h] : undefined} />
          ))}
        </div>
      )}
      <State stack={picture.stack} lists={picture.lists} counts={picture.counts} numbers={picture.numbers} vars={vars} changed={changed} />
    </div>
  );
}

function CallFact({ picture, recording, at }: { picture: CallsPicture; recording: CallRecording; at: number }) {
  const e = recording.events[at];
  const from = e.from ? <code>{e.from}</code> : <>The {picture.caller}</>;
  const to = e.to ? <code>{e.to}</code> : <>the {picture.caller}</>;
  if (e.kind === "call") {
    return e.from === e.to ? (
      <>
        {from} calls its own <code>{e.text}</code>.
      </>
    ) : (
      <>
        {from} calls <code>{e.text}</code> on {to}.
      </>
    );
  }
  if (e.kind === "raise") {
    return (
      <>
        {from} fails with <b>{e.text}</b>. The error goes to {to}.
      </>
    );
  }
  return e.text ? (
    <>
      {from} answers <b>{e.text}</b>.
    </>
  ) : (
    <>{from} is done.</>
  );
}

function CallsView({ picture, recording, at }: { picture: CallsPicture; recording: CallRecording; at: number }) {
  const { events } = recording;
  const names = useMemo(() => ["", ...new Set(events.flatMap((e) => [e.from, e.to, ...Object.keys(e.objects)]).filter(Boolean))], [events]);
  const now = events[at];
  const before = at > 0 ? events[at - 1].objects : {};
  const log = useRef<HTMLOListElement>(null);
  useEffect(() => {
    // Only this list scrolls, never the lesson around it.
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [at]);
  const col = (name: string) => names.indexOf(name);
  const pct = (c: number) => `${((c + 0.5) / names.length) * 100}%`;
  return (
    <div className="il-calls" style={{ "--il-cols": names.length } as React.CSSProperties}>
      <div className="il-cast">
        {names.map((name) => {
          const fields = Object.entries(now.objects[name] ?? {});
          const busy = name === now.to || name === now.from;
          return (
            <div key={name || "caller"} className="il-actor" data-caller={!name} data-busy={busy} data-new={!!name && !(name in now.objects)}>
              <strong>
                {/* A long class name breaks between its words. */}
                {(name || picture.caller).split(/(?<=[a-z])(?=[A-Z])/).map((word, k) => (
                  <Fragment key={k}>
                    {k > 0 && <wbr />}
                    {word}
                  </Fragment>
                ))}
              </strong>
              {fields.map(([k, v]) => (
                <span key={k} data-hot={!!before[name] && before[name][k] !== v}>
                  <i>{k.replace(/^_+/, "")}</i> {v}
                </span>
              ))}
            </div>
          );
        })}
      </div>
      <ol className="il-log" ref={log} tabIndex={0} aria-label="Calls so far">
        {events.slice(0, at + 1).map((e, k) => {
          const [a, b] = [col(e.from), col(e.to)];
          const self = a === b;
          const edge = a === names.length - 1; // no room to the right of the last object
          return (
            <li key={k} data-kind={e.kind} data-now={k === at} data-dir={self ? "self" : a < b ? "right" : "left"} data-edge={self && edge}>
              <span className="il-msg" style={self ? (edge ? { right: `${50 / names.length}%` } : { left: pct(a) }) : { left: pct(Math.min(a, b)), width: `${(Math.abs(a - b) / names.length) * 100}%` }}>
                {/* The whole text stands below the picture. */}
                <em>{(e.text.length > 40 ? `${e.text.slice(0, 37)}…` : e.text) || (e.kind === "return" ? "done" : "")}</em>
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
