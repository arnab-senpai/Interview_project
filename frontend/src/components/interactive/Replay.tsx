import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ArrowLeft, ArrowRight, CornerDownLeft, RotateCcw } from "lucide-react";
import type { CallRecording, CallsPicture, LessonExample, LineRecording, Question, RowPicture, Value } from "../../api/interactive";
import { renderInline } from "../../utils/markdown";
import { LitCode } from "../build/LitCode";
import { Choices } from "./Choices";

/** Inside a list, a string of signs such as "[" needs its quotes to be readable. */
const inList = (v: Value): string => (typeof v === "string" && /^[^\p{L}\p{N}]/u.test(v) ? `"${v}"` : text(v));

/** A Python value, as Python would write it (plain strings without quotes). */
export const text = (v: Value | undefined): string =>
  v === undefined
    ? "–"
    : v === null
      ? "None"
      : v === true
        ? "True"
        : v === false
          ? "False"
          : v === "inf"
            ? "∞"
            : Array.isArray(v)
              ? `[${v.map(inList).join(", ")}]`
              : typeof v === "object"
                ? `{${Object.entries(v).map(([k, x]) => `${k}: ${text(x)}`).join(", ")}}`
                : String(v);

const isDict = (v: Value | undefined): v is Record<string, Value> => !!v && typeof v === "object" && !Array.isArray(v);

const namesIn = (p: RowPicture): string[] => [p.row, ...(p.window ?? []), ...p.pointers, ...p.lists, ...p.numbers, ...[p.counts, p.stack].filter((x): x is string => !!x)];

interface ReplayProps {
  title: string;
  code: string;
  picture: RowPicture | CallsPicture;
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
  const rows = picture.kind === "row" ? (recording as LineRecording).steps : null;
  const events = picture.kind === "calls" ? (recording as CallRecording).events : null;
  const count = (rows ?? events)!.length;
  useEffect(() => setI(Math.min(at, Math.max(0, count - 1))), [recording, at, count]);

  // Steps where something in the picture moves. The lines between them only check or loop.
  const stops = useMemo(() => {
    if (picture.kind !== "row" || !rows) return null;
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
        <RowView picture={picture as RowPicture} recording={recording as LineRecording} at={n} />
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
            <p className="il-fact">{rows ? <LineFact recording={recording as LineRecording} at={n} source={source} /> : <CallFact picture={picture as CallsPicture} recording={recording as CallRecording} at={n} />}</p>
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

function LineFact({ recording, at, source }: { recording: LineRecording; at: number; source: string }) {
  const { vars, changed } = recording.steps[at];
  const before = at > 0 ? recording.steps[at - 1].vars : {};
  const parts = at === 0 ? [] : changed.filter((c) => !Array.isArray(vars[c]) || (vars[c] as Value[]).length <= 8).slice(0, 3);
  if (at === recording.steps.length - 1 && !recording.error) {
    return (
      <>
        The function returns <b>{text(recording.value)}</b>.
      </>
    );
  }
  if (at === 0) return <>The run starts here.</>;
  if (!parts.length) return <>This line ran: {renderInline(`\`${source.replace(/\s+#.*$/, "").trim()}\``)}. Nothing in the picture changed.</>;
  return (
    <>
      {parts.map((name, k) => {
        const now = vars[name];
        const was = before[name];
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

  const row = vars[picture.row];
  if (missing.length || !(Array.isArray(row) || typeof row === "string")) {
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
  const counts = picture.counts ? vars[picture.counts] : undefined;
  const strips = [...(picture.stack ? [picture.stack] : []), ...picture.lists];
  return (
    <div className="il-row-view">
      <div className="il-row" ref={box} tabIndex={0} role="group" aria-label={`${picture.row}. ${marks.map((m) => `${m} is ${text(vars[m])}`).join(", ")}`}>
        <ol>
          {cells.map((c, k) => (
            <li key={k} data-in={inside(k)} data-first={inside(k) && k === left} data-last={inside(k) && k === end} data-at={!picture.window && marks.some((m) => vars[m] === k)}>
              <span className="il-slot">
                <span className="il-cell">{text(c)}</span>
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
                  {name === picture.stack && <span className="il-empty">← top</span>}
                </>
              ) : (
                <span className="il-empty">empty</span>
              )}
            </div>
          );
        })}
        {picture.counts && (
          <div className="il-counts" data-hot={changed.includes(picture.counts)}>
            <span className="il-name">{picture.counts}</span>
            {isDict(counts) && Object.keys(counts).length ? (
              Object.entries(counts).map(([k, v]) => (
                <span key={k} className="il-chip" data-zero={v === 0}>
                  {k} <b>{text(v)}</b>
                </span>
              ))
            ) : (
              <span className="il-empty">empty</span>
            )}
          </div>
        )}
        {picture.numbers.map((name) => (
          <div key={name} className="il-number" data-hot={changed.includes(name)}>
            <span className="il-name">{name}</span>
            <b>{text(vars[name])}</b>
          </div>
        ))}
      </div>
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
              <strong>{name || picture.caller}</strong>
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
                <em>{e.text || (e.kind === "return" ? "done" : "")}</em>
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
