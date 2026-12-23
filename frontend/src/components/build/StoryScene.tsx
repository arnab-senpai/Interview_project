import { useMemo, useState, type KeyboardEvent, type ReactNode } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { ArrowRight, BookOpen, Zap } from "lucide-react";
import type { BarsSpec, StorySpec } from "../../api/build";
import { renderInline } from "../../utils/markdown";
import { Lanes } from "./Lanes";
import { LitCode } from "./LitCode";

type Kind = StorySpec["cast"][number]["kind"];

/** Everything on stage after steps 0..n. A cut empties each part that doesn't keep things, from the next step on. */
function fold(spec: StorySpec, n: number) {
  const keeps = new Set(spec.cast.filter((a) => a.keeps).map((a) => a.id));
  const has: Record<string, string[]> = {};
  const screen: Record<string, string> = {};
  let file: StorySpec["steps"][number]["file"] = null;
  let lanes: StorySpec["steps"][number]["lanes"] = null;
  let clock = "";
  for (let i = 0; i <= n; i++) {
    const s = spec.steps[i];
    if (i > 0 && spec.steps[i - 1].cut) for (const o of Object.keys(has)) has[o] = has[o].filter((a) => keeps.has(a));
    Object.assign(has, s.put);
    Object.assign(screen, s.screen);
    if (s.file) file = s.file;
    if (s.lanes) lanes = s.lanes;
    if (s.clock) clock = s.clock;
  }
  return { has, screen, file, lanes, clock, keeps };
}

/** A small story told in pictures. The reader moves it one step at a time; nothing plays by itself. */
export function StoryScene({ spec }: { spec: StorySpec }) {
  const [at, setAt] = useState(0);
  const still = useReducedMotion();
  const step = spec.steps[at];
  const last = spec.steps.length - 1;
  const { has, screen, file, lanes, clock, keeps } = useMemo(() => fold(spec, at), [spec, at]);
  // The file's box keeps the height of its longest version, so the buttons don't move while stepping.
  const fileLines = Math.max(...spec.steps.map((s) => s.file?.length ?? 0));
  const moves = spec.steps.some((s) => Object.keys(s.put).length > 0);
  const lit = useMemo(() => {
    const lines = spec.code.split("\n");
    return step.lit.map((piece) => lines.findIndex((l) => l.includes(piece)) + 1).sort((a, b) => a - b);
  }, [spec, step]);
  const go = (n: number) => setAt(Math.max(0, Math.min(last, n)));
  const onKey = (e: KeyboardEvent) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    go(at + (e.key === "ArrowRight" ? 1 : -1));
    e.preventDefault();
  };
  return (
    <section className="ss" role="group" aria-label={`Picture story: ${spec.title}`} data-cut={step.cut ?? undefined} onKeyDown={onKey}>
      <div className="ss-head">
        <strong>{spec.title}</strong>
        <span>
          {clock && <b>{clock}</b>} Step {at + 1} of {last + 1}
        </span>
      </div>
      {spec.cast.length > 0 && (
      <div className="ss-stage" style={{ ["--ss-n" as string]: spec.cast.length }}>
        {step.cut === "power" && (
          <span className="ss-bolt">
            <Zap size={15} aria-hidden /> Power cut
          </span>
        )}
        {spec.cast.map((a, i) => {
          const orders = Object.keys(has).filter((o) => has[o].includes(a.id));
          const wiped = !!step.cut && !a.keeps;
          const words = screen[a.id];
          return (
            <div key={a.id} className="ss-actor" data-kind={a.kind} data-wiped={wiped} data-focus={step.focus.includes(a.id)}>
              {i > 0 && <ArrowRight className="ss-arrow" size={18} aria-hidden />}
              <div className="ss-pic">
                <Picture kind={a.kind} words={words} />
                {words && a.kind !== "phone" && <span className="ss-says">{words}</span>}
              </div>
              <div className="ss-name">
                <strong>{a.name}</strong>
                {a.sub && <span>{a.sub}</span>}
              </div>
              {moves && (
                <div role="group" className="ss-tray" data-quiet={a.kind === "phone" && !orders.length} aria-label={`${a.name} has: ${wiped || !orders.length ? "nothing" : orders.join(", ")}`}>
                  <AnimatePresence initial={false} mode="popLayout">
                    {orders.map((o) => (
                      <motion.span
                        key={o}
                        className="ss-order"
                        data-gone={wiped}
                        data-kept={!!step.cut && keeps.has(a.id)}
                        initial={still ? false : { opacity: 0, x: -36 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, transition: { duration: still ? 0 : 0.15 } }}
                        transition={{ duration: 0.45, ease: "easeOut" }}
                      >
                        {o}
                      </motion.span>
                    ))}
                  </AnimatePresence>
                </div>
              )}
            </div>
          );
        })}
      </div>
      )}
      {lanes && <div className="ss-lanes"><Lanes lanes={lanes} group={spec.id} /></div>}
      {fileLines > 0 && (
        <div className="ss-file" style={{ minHeight: 40 + 31 * fileLines }}>
          <span>In the file</span>
          <ol>
            {!file?.length && <li>Nothing yet</li>}
            {file?.map((l, i) => (
              <li key={i} data-state={l.state}>
                <code>{l.text}</code>
                {l.state === "bad" && <em>damaged</em>}
                {l.state === "skip" && <em>skipped</em>}
              </li>
            ))}
          </ol>
        </div>
      )}
      {spec.code && (
        <div className="ss-code">
          <p>
            <BookOpen size={13} aria-hidden /> <strong>Example</strong> Just to read, no need to type it in.
          </p>
          <LitCode code={spec.code} lit={lit} label="Example code for this picture" />
        </div>
      )}
      <p className="ss-say" aria-live="polite">
        {renderInline(step.say)}
      </p>
      <div className="cs-controls">
        <button className="cs-btn" onClick={() => go(at - 1)} disabled={at === 0}>
          Back
        </button>
        <button className="cs-btn" data-primary onClick={() => go(at + 1)} disabled={at === last}>
          Next step
        </button>
        <button className="cs-btn" onClick={() => go(0)} disabled={at === 0}>
          Restart
        </button>
        <span className="cs-dots" aria-hidden>
          {spec.steps.map((_, i) => (
            <i key={i} data-on={i <= at} />
          ))}
        </span>
      </div>
    </section>
  );
}

function Picture({ kind, words }: { kind: Kind; words?: string }) {
  if (kind === "phone") {
    return (
      <span className="ss-phone">
        <i aria-hidden />
        <span>{words}</span>
      </span>
    );
  }
  return (
    <svg className="ss-art" viewBox="0 0 96 80" aria-hidden>
      {ART[kind]}
    </svg>
  );
}

// Colours come from classes (index.css), so the pictures follow the theme and go dark in a power cut.
const ART: Record<Exclude<Kind, "phone">, ReactNode> = {
  server: (
    <>
      <rect className="a-base" x="20" y="6" width="56" height="68" rx="6" />
      {[13, 33, 53].map((y) => (
        <g key={y}>
          <rect className="a-panel" x="26" y={y} width="44" height="15" rx="3" />
          <circle className="a-light" cx="33" cy={y + 7.5} r="2.8" />
          <path className="a-line" d={`M43 ${y + 5}h20M43 ${y + 10}h13`} />
        </g>
      ))}
    </>
  ),
  memory: (
    <>
      <path className="a-base" d="M6 22a4 4 0 0 1 4-4h76a4 4 0 0 1 4 4v28h-8v8H14v-8H6z" />
      {[14, 33, 52, 71].map((x) => (
        <rect key={x} className="a-chip" x={x - 1} y="26" width="13" height="18" rx="2" />
      ))}
      <path className="a-pins" d="M20 53v5M28 53v5M36 53v5M44 53v5M52 53v5M60 53v5M68 53v5M76 53v5" />
    </>
  ),
  disk: (
    <>
      <rect className="a-base" x="14" y="4" width="68" height="72" rx="7" />
      <circle className="a-platter" cx="46" cy="36" r="26" />
      <circle className="a-ring" cx="46" cy="36" r="17" />
      <circle className="a-hub" cx="46" cy="36" r="6" />
      <path className="a-arm" d="M73 67 53 44" />
      <circle className="a-hub" cx="73" cy="67" r="4.5" />
    </>
  ),
  person: (
    <>
      <path className="a-shirt" d="M16 78c0-20 13-29 32-29s32 9 32 29z" />
      <path className="a-apron" d="M37 51h22l4 27H33z" />
      <circle className="a-skin" cx="48" cy="28" r="18" />
      <path className="a-hair" d="M30 27c-1-14 8-21 18-21s19 7 18 21c-5-3-8-7-9-10-6 6-17 9-27 10z" />
      <circle className="a-ink" cx="42" cy="31" r="1.9" />
      <circle className="a-ink" cx="55" cy="31" r="1.9" />
      <path className="a-smile" d="M43 38c3 3 8 3 11 0" />
    </>
  ),
  board: (
    <>
      <path className="a-legs" d="M26 58 18 78M70 58l8 20" />
      <rect className="a-frame" x="8" y="6" width="80" height="54" rx="4" />
      <rect className="a-white" x="13" y="11" width="70" height="44" rx="2" />
      <path className="a-scribble" d="M20 22c6-4 9 4 15 0s9 4 15 0M20 33h27M20 43c5-3 8 3 13 0" />
      <rect className="a-eraser" x="60" y="42" width="18" height="9" rx="2" />
    </>
  ),
  ledger: (
    <>
      <path className="a-cover" d="M6 16h84v56H6z" />
      <path className="a-page" d="M48 18C38 10 22 9 10 12v54c12-3 28-2 38 6 10-8 26-9 38-6V12C74 9 58 10 48 18z" />
      <path className="a-line" d="M18 24c8-1 15 0 23 4M18 34c8-1 15 0 23 4M18 44c8-1 15 0 23 4M78 24c-8-1-15 0-23 4M78 34c-8-1-15 0-23 4" />
      <path className="a-spine" d="M48 18v54" />
    </>
  ),
  shop: (
    <>
      <rect className="a-wall" x="14" y="30" width="68" height="46" rx="2" />
      <path className="a-awning" d="M12 10h72l6 20H6z" />
      <path className="a-stripe" d="M27 10h12l-1 20H22zM56 10h12l6 20H58z" />
      <rect className="a-window" x="21" y="40" width="28" height="20" rx="2" />
      <rect className="a-door" x="57" y="40" width="17" height="36" rx="2" />
    </>
  ),
};

/** Two ways to spend time, drawn to the same scale. */
export function CompareBars({ spec }: { spec: BarsSpec }) {
  const total = (r: BarsSpec["rows"][number]) => r.parts.reduce((n, p) => n + p.size, 0);
  const longest = Math.max(...spec.rows.map(total));
  return (
    <figure className="sb">
      <figcaption>{spec.title}</figcaption>
      {spec.rows.map((r) => (
        <div key={r.label} className="sb-row">
          <span className="sb-label">
            {r.label}
            <b>
              {total(r)} {spec.unit}
            </b>
          </span>
          <span className="sb-track">
            {r.parts.map((p) => (
              <span key={p.text} className="sb-part" style={{ width: `${(p.size / longest) * 100}%` }}>
                {p.text}
              </span>
            ))}
          </span>
        </div>
      ))}
      <p>{spec.note}</p>
    </figure>
  );
}
