import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { BellRing, ChevronLeft, ChevronRight, RotateCcw, Zap } from "lucide-react";
import type { TimelineStep } from "../../api/build";
import { LitCode } from "./LitCode";

/**
 * One short run of the learner's own store, step by step. Each order sits in the lane that says what a power
 * cut at this moment would do to it. The lanes come from the failure rig, which restarts the store on every
 * file the cut could leave behind, so this works for any file format the learner invents.
 */
const LANES = [
  { id: "app", title: "Only in the app", sub: "Gone if the power fails" },
  { id: "cache", title: "In the system's cache", sub: "May or may not come back" },
  { id: "disk", title: "On the disk", sub: "Always comes back" },
] as const;

function laneOf(step: TimelineStep, order: string): (typeof LANES)[number]["id"] {
  return step.safe.includes(order) ? "disk" : step.maybe.includes(order) ? "cache" : "app";
}

function describe(s: TimelineStep): { what: string; detail?: string } {
  switch (s.kind) {
    case "order":
      return { what: `New order: ${s.text}` };
    case "write":
      return { what: "write() replaces the whole file", detail: s.text };
    case "append":
      return { what: "append() adds to the file", detail: s.text };
    case "sync":
      return { what: "sync() waits for the disk" };
    case "confirm":
      return { what: `The customer of ${s.text} sees "Order placed"` };
  }
}

export function RunTimeline({ steps, title, code }: { steps: TimelineStep[]; title: string; code: string }) {
  const [at, setAt] = useState(0);
  const [cut, setCut] = useState(false);
  useEffect(() => {
    setAt(0);
    setCut(false);
  }, [steps]);
  const step = steps[Math.min(at, steps.length - 1)];
  if (!step) return null;
  const go = (n: number) => {
    setCut(false);
    setAt(Math.max(0, Math.min(steps.length - 1, n)));
  };
  const lost = step.confirmed.filter((o) => !step.worst.includes(o));
  const quietlyLost = step.placed.filter((o) => !step.worst.includes(o) && !step.confirmed.includes(o));
  const d = describe(step);
  return (
    <section className="bt" data-cut={cut} aria-label={title}>
      <div className="bt-head">
        <h3>{title}</h3>
        <span className="bt-clock">
          Step {at + 1} of {steps.length} · {step.clock.toFixed(1)} ms
        </span>
      </div>
      <p className="bt-say" aria-live="polite">
        {d.what}
        {d.detail?.trim() && <code>{d.detail.trim()}</code>}
      </p>
      <LitCode code={code} lit={step.line ? [step.line] : []} label="The code that is running" />
      <div className="bt-lanes">
        {LANES.map((lane) => (
          <div key={lane.id} className="bt-lane" data-lane={lane.id}>
            <div className="bt-lane-name">
              <strong>{lane.title}</strong>
              <span>{lane.sub}</span>
            </div>
            <div className="bt-orders">
              {step.placed
                .filter((o) => laneOf(step, o) === lane.id)
                .map((o) => {
                  const told = step.confirmed.includes(o);
                  const state = !cut ? (told && lane.id !== "disk" ? "risk" : told ? "told" : "new") : step.worst.includes(o) ? "back" : told ? "gone" : "dropped";
                  const label = { risk: "customer told, not safe", told: "customer told, safe", new: "customer not told yet", back: "comes back", gone: "customer told, order gone", dropped: "gone, customer was never told" }[state];
                  return (
                    <motion.span layoutId={`${title}-${o}`} key={o} className="bt-order" data-state={state} title={`${o}: ${label}`} aria-label={`${o}: ${label}`}>
                      {o}
                      {told && <BellRing size={11} aria-hidden />}
                    </motion.span>
                  );
                })}
            </div>
          </div>
        ))}
      </div>
      <div className="bt-controls">
        <button className="btn-secondary ex-btn" onClick={() => go(at - 1)} disabled={at === 0} aria-label="Previous step">
          <ChevronLeft size={15} aria-hidden />
        </button>
        <input type="range" min={0} max={steps.length - 1} value={at} onChange={(e) => go(Number(e.target.value))} aria-label="Step in the run" aria-valuetext={d.what} />
        <button className="btn-secondary ex-btn" onClick={() => go(at + 1)} disabled={at === steps.length - 1} aria-label="Next step">
          <ChevronRight size={15} aria-hidden />
        </button>
        {cut ? (
          <button className="btn-secondary ex-btn" onClick={() => setCut(false)}>
            <RotateCcw size={14} aria-hidden /> Power back on
          </button>
        ) : (
          <button className="btn-secondary ex-btn bt-cut" onClick={() => setCut(true)}>
            <Zap size={14} aria-hidden /> Cut the power here
          </button>
        )}
      </div>
      {cut ? (
        <p className="bt-result" data-bad={lost.length > 0} role="status">
          {lost.length > 0
            ? `At worst, ${lost.join(", ")} ${lost.length === 1 ? "is" : "are"} gone, and ${lost.length === 1 ? "that customer was" : "those customers were"} told "Order placed".`
            : quietlyLost.length > 0
              ? `At worst, ${quietlyLost.join(", ")} ${quietlyLost.length === 1 ? "is" : "are"} gone, but nobody was told it was placed. That customer can order again.`
              : step.placed.length
                ? "Every order comes back."
                : "No orders yet, so nothing to lose."}
        </p>
      ) : (
        <p className="bt-key">
          <span>
            <BellRing size={11} aria-hidden /> the customer was told
          </span>
          <span>
            <i data-state="risk" /> told, but not safe
          </span>
        </p>
      )}
    </section>
  );
}
