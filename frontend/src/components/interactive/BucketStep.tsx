import { useEffect, useRef, useState } from "react";
import { CircleCheck, Send } from "lucide-react";
import { NextButton, SideBySide, type Side } from "../build/LessonParts";
import type { StepProps } from "./InteractiveLesson";
import { LessonText } from "./LessonText";

const TRY = [
  { id: "refused", text: "Send requests quickly until one is refused." },
  { id: "back", text: "Wait for a token to drip back, then get one more through." },
  { id: "burst", text: "Change the size so that five at once all pass." },
];

/** A token bucket in real time. The same arithmetic the learner writes in the next step. */
export function BucketStep({ lesson, scenes, step, data, done, save, onNext, nextLabel }: StepProps) {
  const [view, setView] = useState<Side>("lesson");
  const [size, setSize] = useState(3);
  const [every, setEvery] = useState(5);
  const bucket = useRef({ tokens: 3, last: Date.now() });
  const refused = useRef(false);
  const [log, setLog] = useState<Array<{ id: number; ok: boolean }>>([]);
  const nextId = useRef(1);
  const [, tick] = useState(0);
  const tried = data.tried ?? [];

  const refill = (cap = size) => {
    const b = bucket.current;
    const now = Date.now();
    b.tokens = Math.min(cap, b.tokens + (now - b.last) / 1000 / every);
    b.last = now;
    return b;
  };
  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 100);
    return () => window.clearInterval(t);
  }, []);
  refill();

  const send = (n: number) => {
    const b = refill();
    const results = Array.from({ length: n }, () => {
      const ok = b.tokens >= 1;
      if (ok) b.tokens -= 1;
      return { id: nextId.current++, ok };
    });
    const now = new Set(tried);
    if (results[0].ok && refused.current) now.add("back");
    if (results.some((r) => !r.ok)) {
      now.add("refused");
      refused.current = true;
    }
    if (n === 5 && results.every((r) => r.ok)) now.add("burst");
    setLog((l) => [...l, ...results].slice(-14));
    if (now.size !== tried.length) save({ ...data, tried: [...now] }, now.size === TRY.length);
  };

  const { tokens } = bucket.current;
  const whole = Math.floor(tokens);
  const full = tokens >= size;
  const answer = log[log.length - 1];
  return (
    <SideBySide
      label="Try it"
      view={view}
      onView={setView}
      left={
        <>
          <h2>{step.title}</h2>
          <p className="build-goal">{step.goal}</p>
          <LessonText text={step.text} lesson={lesson} scenes={scenes} />
        </>
      }
      right={
        <>
          <section className="build-card il-toy">
            <h3>One phone number's bucket</h3>
            <div className="il-bucket" role="img" aria-label={`${whole} of ${size} tokens`}>
              {Array.from({ length: size }, (_, i) => (
                <span key={i} data-on={i < whole}>
                  {i === whole && !full && <i style={{ height: `${(tokens - whole) * 100}%` }} />}
                </span>
              ))}
            </div>
            <p className="il-toy-say">
              <b>
                {whole} {whole === 1 ? "token" : "tokens"}
              </b>
              {full ? ". The bucket is full, so nothing more drips in." : `. The next one comes in ${((1 - (tokens - whole)) * every).toFixed(1)} s.`}
            </p>
            <div className="il-toy-buttons">
              <button className="btn-primary" onClick={() => send(1)}>
                <Send size={14} aria-hidden /> Send a request
              </button>
              <button className="btn-secondary" onClick={() => send(5)}>
                Send 5 at once
              </button>
            </div>
            <p className="il-answers" role="status">
              {log.map((r) => (
                <span key={r.id} data-ok={r.ok}>
                  {r.ok ? "OK" : "429"}
                </span>
              ))}
              {!answer && "The answers show up here. 429 means refused: too many requests."}
            </p>
            <div className="il-sliders">
              <label>
                Size <b>{size}</b>
                <input
                  type="range"
                  min={1}
                  max={10}
                  value={size}
                  onChange={(e) => {
                    const v = Number(e.target.value);
                    // A bigger bucket doesn't come with free tokens.
                    refill(Math.max(v, size));
                    bucket.current.tokens = Math.min(v, bucket.current.tokens);
                    setSize(v);
                  }}
                />
              </label>
              <label>
                One token back every <b>{every} s</b>
                <input
                  type="range"
                  min={1}
                  max={10}
                  value={every}
                  onChange={(e) => {
                    refill();
                    setEvery(Number(e.target.value));
                  }}
                />
              </label>
            </div>
          </section>
          <section className="build-checks" aria-label="Things to try">
            <ol>
              {TRY.map((t) => (
                <li key={t.id} data-state={tried.includes(t.id) ? "done" : "now"}>
                  {tried.includes(t.id) ? <CircleCheck size={16} aria-label="Done:" /> : <span className="lab-radio" aria-hidden />}
                  <div>
                    <strong>{t.text}</strong>
                    {t.id === "burst" && !tried.includes("burst") && size >= 5 && whole < 5 && <p>A bigger bucket has to fill first. Give it a moment.</p>}
                  </div>
                </li>
              ))}
            </ol>
          </section>
          {done && <NextButton label={nextLabel} onClick={onNext} />}
        </>
      }
    />
  );
}
