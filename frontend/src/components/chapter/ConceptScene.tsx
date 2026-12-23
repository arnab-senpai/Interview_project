import React, { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { indentStyle } from "../CodeBlock";
import type { SceneLink, SceneSpec } from "../../api/prep";

/**
 * A concept scene: objects drawn as cards, method calls travelling between them as tokens, and the code
 * line each step explains lit beside it. The reader steps at their own pace; nothing plays by itself.
 * The picture for step n is the fold of steps 0..n, so Back and Restart are exact.
 */

interface Folded {
  shown: Set<string>;
  links: SceneLink[];
  notes: Record<string, string>;
}

/** Steps 0..n applied in order. With settled false, step n's field changes wait for its tokens to land. */
function fold(spec: SceneSpec, n: number, settled: boolean): Folded {
  const shown = new Set<string>();
  let links: SceneLink[] = [];
  const notes: Record<string, string> = {};
  const same = (a: SceneLink, b: SceneLink) => a.from === b.from && a.to === b.to;
  for (let i = 0; i <= n; i++) {
    const s = spec.steps[i];
    s.show.forEach((id) => shown.add(id));
    s.hide.forEach((id) => shown.delete(id));
    links = links.filter((l) => shown.has(l.from) && shown.has(l.to) && !s.unlink.some((u) => same(u, l)));
    s.link.forEach((l) => links.push(l));
    if (i < n || settled) Object.assign(notes, s.set);
  }
  return { shown, links, notes };
}

type Pt = { x: number; y: number };
type Phase = { k: number; part: "go" | "back" | "fail" } | null;

const PAD = 14;
const ROW = 94;
const BH = 54;

/** Shrink a card's text until it fits the card, down to a floor; letters average about 0.56em a character. */
function fit(text: string, width: number, max: number): number {
  return Math.max(9.5, Math.min(max, (width - 14) / Math.max(1, text.length * 0.56)));
}

export const ConceptScene: React.FC<{ spec: SceneSpec }> = ({ spec }) => {
  const [idx, setIdx] = useState(0);
  const [phase, setPhase] = useState<Phase>(null);
  const [choice, setChoice] = useState<number | null>(null);
  const [width, setWidth] = useState(520);
  const boxRef = useRef<HTMLDivElement | null>(null);
  const codeRef = useRef<HTMLPreElement | null>(null);
  const failTimer = useRef<number | undefined>(undefined);
  const reduce = useReducedMotion();
  const markerId = `cs-arrow-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;

  useLayoutEffect(() => {
    const el = boxRef.current;
    if (!el) return;
    // Zero while hidden, such as behind the Lesson switch on a phone: keep the last real width.
    const measure = () => el.clientWidth > 0 && setWidth(el.clientWidth);
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => () => window.clearTimeout(failTimer.current), []);

  const step = spec.steps[idx];
  const settled = phase === null;
  const state = useMemo(() => fold(spec, idx, settled), [spec, idx, settled]);
  const codeLines = useMemo(() => spec.code.replace(/\n$/, "").split("\n"), [spec.code]);

  const narrow = width < 460;
  const [cols, rows] = narrow ? (spec.narrowGrid ?? [spec.grid[1], spec.grid[0]]) : spec.grid;
  const colW = (width - 2 * PAD) / cols;
  const bw = Math.min(176, colW - (narrow ? 8 : 18));
  const height = PAD * 2 + (rows - 1) * ROW + BH + 6;
  const center = (id: string): Pt => {
    const a = spec.cast.find((c) => c.id === id)!;
    const [c, r] = narrow ? (a.narrowAt ?? [a.at[1], a.at[0]]) : a.at;
    return { x: PAD + colW * (c + 0.5), y: PAD + 3 + r * ROW + BH / 2 };
  };
  /** Where the line from a towards b leaves a's card. */
  const edge = (a: Pt, b: Pt): Pt => {
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const t = Math.min((bw / 2 + 3) / Math.abs(dx || 1e-6), (BH / 2 + 3) / Math.abs(dy || 1e-6));
    return { x: a.x + dx * t, y: a.y + dy * t };
  };
  const ends = (from: string, to: string): [Pt, Pt] => {
    const a = center(from);
    const b = center(to);
    return [edge(a, b), edge(b, a)];
  };

  // Keep the lit code line in view inside the code box, without moving the page.
  useEffect(() => {
    const pre = codeRef.current;
    const first = pre?.querySelector<HTMLElement>("[data-on='true']");
    if (!pre || !first) return;
    const top = first.offsetTop; // the code box is positioned, so this is relative to it
    if (top < pre.scrollTop || top > pre.scrollTop + pre.clientHeight - 40) {
      pre.scrollTo({ top: Math.max(0, top - 24), behavior: reduce ? "auto" : "smooth" });
    }
  }, [idx, reduce]);

  const go = (n: number) => {
    if (n < 0 || n >= spec.steps.length) return;
    window.clearTimeout(failTimer.current);
    const forward = n === idx + 1;
    setIdx(n);
    setChoice(null);
    setPhase(forward && !reduce && spec.steps[n].send.length ? { k: 0, part: "go" } : null);
  };

  const nextToken = (k: number) => setPhase(k + 1 < step.send.length ? { k: k + 1, part: "go" } : null);
  const tokenDone = () => {
    if (!phase) return;
    const m = step.send[phase.k];
    if (phase.part === "go" && m.fail) {
      setPhase({ k: phase.k, part: "fail" });
      failTimer.current = window.setTimeout(() => nextToken(phase.k), 650);
    } else if (phase.part === "go" && m.reply) {
      setPhase({ k: phase.k, part: "back" });
    } else {
      nextToken(phase.k);
    }
  };

  const onKey = (e: React.KeyboardEvent) => {
    if ((e.target as HTMLElement).closest(".cs-predict")) return;
    if (e.key === "ArrowRight") {
      go(idx + 1);
      e.preventDefault();
    } else if (e.key === "ArrowLeft") {
      go(idx - 1);
      e.preventDefault();
    }
  };

  const lit = new Set(step.code);
  const focus = settled ? new Set(step.focus) : new Set<string>();
  const failed = settled ? new Set(step.fail) : new Set<string>();
  const travelling = phase ? step.send[phase.k] : null;

  let token: React.ReactNode = null;
  if (phase && travelling) {
    const [a, b] = ends(travelling.from, travelling.to);
    const back = phase.part === "back";
    const label = back ? travelling.reply : phase.part === "fail" ? "raises" : travelling.label;
    const tone = phase.part === "fail" ? "fail" : back ? "reply" : "call";
    token =
      phase.part === "fail" ? (
        <g className="cs-token" data-tone={tone} transform={`translate(${b.x} ${b.y})`}>
          <circle r={7} />
          <text y={-13} textAnchor="middle">{label}</text>
        </g>
      ) : (
        <motion.g
          key={`${idx}-${phase.k}-${phase.part}`}
          className="cs-token"
          data-tone={tone}
          initial={back ? { x: b.x, y: b.y } : { x: a.x, y: a.y }}
          animate={back ? { x: a.x, y: a.y } : { x: b.x, y: b.y }}
          transition={{ duration: back ? 0.5 : 0.65, ease: "easeInOut" }}
          onAnimationComplete={tokenDone}
        >
          <circle r={7} />
          <text y={-13} textAnchor="middle">{label}</text>
        </motion.g>
      );
  }

  const predict = step.predict;

  return (
    <div className="cs" role="group" aria-label={`Animated scene: ${spec.title}`} onKeyDown={onKey}>
      <div className="cs-head">
        <span className="cs-title">{spec.title}</span>
        <span className="cs-count">
          Step {idx + 1} of {spec.steps.length}
        </span>
      </div>
      <div className="cs-stage" ref={boxRef}>
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={step.say}>
          <defs>
            <marker id={markerId} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0 0L10 5L0 10z" className="cs-arrowhead" />
            </marker>
          </defs>
          {state.links.map((l) => {
            const [a, b] = ends(l.from, l.to);
            return (
              <line
                key={`${l.from}-${l.to}`}
                className="cs-link"
                data-style={l.style}
                x1={a.x}
                y1={a.y}
                x2={b.x}
                y2={b.y}
                markerEnd={l.style === "ref" ? `url(#${markerId})` : undefined}
              />
            );
          })}
          <AnimatePresence initial={false}>
            {spec.cast
              .filter((c) => state.shown.has(c.id))
              .map((c) => {
                const p = center(c.id);
                const note = state.notes[c.id] ?? c.note;
                return (
                  <motion.g
                    key={c.id}
                    className="cs-card"
                    data-kind={c.kind}
                    data-state={failed.has(c.id) ? "fail" : focus.has(c.id) ? "focus" : undefined}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.3 }}
                  >
                    <rect x={p.x - bw / 2} y={p.y - BH / 2} width={bw} height={BH} rx={4} />
                    <text className="cs-name" x={p.x} y={p.y - 4} textAnchor="middle" fontSize={fit(c.name, bw, 14)}>
                      {c.name}
                    </text>
                    {note && (
                      <text className="cs-note" x={p.x} y={p.y + 15} textAnchor="middle" fontSize={fit(note, bw, 12.5)}>
                        {note}
                      </text>
                    )}
                  </motion.g>
                );
              })}
          </AnimatePresence>
          {token}
        </svg>
      </div>
      <div className="cs-caption">
        <p className="cs-say" aria-live="polite">
          {step.say}
        </p>
        {step.note && settled && <p className="cs-margin">{step.note}</p>}
        {predict && (
          <div className="cs-predict">
            <p className="cs-q">Predict: {predict.question}</p>
            {predict.options.map((o, i) => (
              <button
                key={o}
                className="cs-option"
                data-result={choice === null ? undefined : i === predict.answer ? "right" : i === choice ? "wrong" : undefined}
                aria-pressed={choice === i}
                onClick={() => setChoice(i)}
              >
                {o}
              </button>
            ))}
            {choice !== null && (
              <p className="cs-why">
                {choice === predict.answer ? "Right. " : "Not quite. "}
                {predict.why}
              </p>
            )}
          </div>
        )}
      </div>
      <pre className="cs-code" ref={codeRef} tabIndex={0} aria-label={`${spec.language === "java" ? "Java" : "Python"} code for this scene`}>
        {codeLines.map((ln, i) => (
          <span key={i} style={indentStyle(ln)} data-on={lit.has(i + 1)} data-dim={lit.size > 0 && !lit.has(i + 1)}>
            {ln || " "}
          </span>
        ))}
      </pre>
      <div className="cs-controls">
        <button className="cs-btn" onClick={() => go(idx - 1)} disabled={idx === 0} aria-label="Previous step">
          Back
        </button>
        <button className="cs-btn" data-primary onClick={() => go(idx + 1)} disabled={idx === spec.steps.length - 1}>
          {predict && choice === null ? "Show me" : "Next step"}
        </button>
        <button className="cs-btn" onClick={() => go(0)} disabled={idx === 0}>
          Restart
        </button>
        <span className="cs-dots" aria-hidden>
          {spec.steps.map((_, i) => (
            <i key={i} data-on={i <= idx} />
          ))}
        </span>
      </div>
    </div>
  );
};

export default ConceptScene;
