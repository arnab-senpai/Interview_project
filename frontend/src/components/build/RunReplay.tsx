import { useEffect, useState } from "react";
import { BellRing, ChevronLeft, ChevronRight, RotateCcw, Zap } from "lucide-react";
import type { Replay } from "../../api/build";
import { LitCode } from "./LitCode";
import { Lanes } from "./Lanes";

/** One short run of some code, step by step. The failure rig works out every picture by running that code. */
export function RunReplay({ replay, title, code }: { replay: Replay; title: string; code: string }) {
  const [at, setAt] = useState(0);
  const [broken, setBroken] = useState(false);
  useEffect(() => {
    setAt(0);
    setBroken(false);
  }, [replay]);
  const { steps } = replay;
  const step = steps[Math.min(at, steps.length - 1)];
  if (!step) return null;
  const last = steps[steps.length - 1].clock;
  const go = (n: number) => {
    setBroken(false);
    setAt(Math.max(0, Math.min(steps.length - 1, n)));
  };
  const after = broken ? step.break : undefined;
  return (
    <section className="bt" aria-label={title}>
      <div className="bt-head">
        <h3>{title}</h3>
        <span className="bt-clock">
          Step {at + 1} of {steps.length}
          {last > 0 && `, at ${last >= 2000 ? `${(step.clock / 1000).toFixed(1)} s` : `${step.clock.toFixed(1)} ms`}`}
        </span>
      </div>
      <p className="bt-say" aria-live="polite">
        {step.say}
        {step.detail && <code>{step.detail}</code>}
      </p>
      <LitCode code={code} lit={step.line ? [step.line] : []} label="The code that is running" />
      <Lanes lanes={(after ?? step).lanes} group={title} />
      <div className="bt-controls">
        <button className="btn-secondary ex-btn" onClick={() => go(at - 1)} disabled={at === 0} aria-label="Previous step">
          <ChevronLeft size={15} aria-hidden />
        </button>
        <input type="range" min={0} max={steps.length - 1} value={at} onChange={(e) => go(Number(e.target.value))} aria-label="Step in the run" aria-valuetext={step.say} />
        <button className="btn-secondary ex-btn" onClick={() => go(at + 1)} disabled={at === steps.length - 1} aria-label="Next step">
          <ChevronRight size={15} aria-hidden />
        </button>
        {step.break && (
          <button className="btn-secondary ex-btn" onClick={() => setBroken(!broken)}>
            {broken ? <RotateCcw size={14} aria-hidden /> : <Zap size={14} aria-hidden />} {broken ? replay.fixLabel : replay.breakLabel}
          </button>
        )}
      </div>
      {after ? (
        <p className="bt-result" data-bad={after.bad} role="status">
          {after.say}
        </p>
      ) : (
        <p className="bt-key">
          {replay.key.map((k) => (
            <span key={k.text}>
              {k.bell ? <BellRing size={11} aria-hidden /> : <i data-state={k.state} />} {k.text}
            </span>
          ))}
        </p>
      )}
    </section>
  );
}
