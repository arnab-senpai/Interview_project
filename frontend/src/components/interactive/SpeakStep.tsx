import { useState } from "react";
import { Mic, Square } from "lucide-react";
import { SideBySide, type Side } from "../build/LessonParts";
import { SampleAnswer } from "./CodeStep";
import type { StepProps } from "./InteractiveLesson";
import { LessonText } from "./LessonText";
import { clockText, useClock } from "./useClock";

/** Answer aloud against the clock, then mark your own answer. Nothing is recorded. */
export function SpeakStep({ lesson, scenes, step, data, done, save, finale }: StepProps) {
  const s = step.speak!;
  const [view, setView] = useState<Side>("lesson");
  const [since, setSince] = useState<number | null>(null);
  const [took, setTook] = useState<number | null>(null);
  const [sample, setSample] = useState(done);
  const seconds = useClock(since, since !== null && took === null);
  const running = since !== null && took === null;
  const ticked = data.ticked;
  return (
    <SideBySide
      label="Answer"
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
          <section className="build-card il-question">
            <span className="build-kicker">
              <Mic size={13} aria-hidden /> The interviewer asks
            </span>
            <p>{s.question}</p>
            <div className="il-toy-buttons">
              {running ? (
                <button className="btn-primary" onClick={() => setTook(seconds)}>
                  <Square size={13} aria-hidden /> I'm done
                </button>
              ) : (
                <button
                  className={ticked ? "btn-secondary" : "btn-primary"}
                  onClick={() => {
                    setTook(null);
                    setSince(Date.now());
                  }}
                >
                  {took === null && !ticked ? "Start the clock" : "Try again"}
                </button>
              )}
              <span className="il-clock" data-over={(took ?? seconds) > s.minutes * 60}>
                {clockText(took ?? seconds)} of {s.minutes}:00
              </span>
            </div>
            <p className="build-meta">Nothing is recorded. You mark your own answer.</p>
            <label className="build-field">
              <strong>Can't talk right now?</strong>
              <span>Type it instead, in the words you would say.</span>
              <textarea className="chapter-textarea" maxLength={6000} value={data.text ?? ""} onChange={(e) => save({ ...data, text: e.target.value })} />
            </label>
            {!ticked && (
              <button className="btn-secondary" disabled={took === null && !(data.text ?? "").trim()} onClick={() => save({ ...data, ticked: [] }, true)}>
                Check my answer
              </button>
            )}
          </section>
          {ticked && (
            <section className="build-card il-points">
              <h3>Tick only what you really said</h3>
              {s.points.map((p, i) => (
                <label key={p}>
                  <input type="checkbox" checked={ticked.includes(i)} onChange={(e) => save({ ...data, ticked: e.target.checked ? [...ticked, i] : ticked.filter((x) => x !== i) }, true)} />
                  <span>{p}</span>
                </label>
              ))}
              <p className="il-score">
                {ticked.length} of {s.points.length}
              </p>
              {!sample && (
                <button className="btn-secondary" onClick={() => setSample(true)}>
                  Show our answer
                </button>
              )}
            </section>
          )}
          {ticked && sample && <SampleAnswer text={s.example} />}
          {ticked && finale}
        </>
      }
    />
  );
}
