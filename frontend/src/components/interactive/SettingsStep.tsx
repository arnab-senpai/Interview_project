import { useState } from "react";
import { CircleCheck, CircleX } from "lucide-react";
import type { ModelRun } from "../../api/interactive";
import { NextButton, SideBySide, type Side } from "../build/LessonParts";
import { Choices } from "./Choices";
import { SampleAnswer } from "./CodeStep";
import type { StepProps } from "./InteractiveLesson";
import { LessonText } from "./LessonText";

const MIN_REASON = 40;

/** Choices whose cost shows in numbers. The server has already worked out every combination. */
export function SettingsStep({ lesson, scenes, step, data, done, save, onNext, nextLabel }: StepProps) {
  const s = step.settings!;
  const [view, setView] = useState<Side>("lesson");
  const choices = data.choices ?? s.controls.map((c) => c.start);
  const key = choices.join("|");
  const history = data.history ?? [];
  const run = s.results[key];
  const guessed = !s.predict || data.predicted !== undefined;
  const goalOf = (id: string) => s.goals.find((g) => g.result === id);
  const met = (r: ModelRun) => s.goals.every((g) => r.results.find((x) => x.id === g.result)!.value <= g.atMost);
  const good = guessed && met(run);
  const text = data.text ?? "";
  const reasoned = text.trim().length >= MIN_REASON;

  const pick = (i: number, value: string | number) => {
    if (choices[i] === value) return;
    save({ ...data, choices: choices.map((c, k) => (k === i ? value : c)), history: [...history.filter((h) => h !== key), key].slice(-6) });
  };
  const earlier = history.filter((h) => h !== key && s.results[h]);

  return (
    <SideBySide
      label="Set it"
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
          {s.predict && (
            <section className="build-card il-predict">
              <h3>First, a guess</h3>
              <Choices question={s.predict} picked={data.predicted ?? null} onPick={(i) => save({ ...data, predicted: i })} />
            </section>
          )}
          {guessed && (
            <>
              <section className="build-card il-set">
                <h3>Your settings</h3>
                {s.controls.map((c, i) => (
                  <fieldset key={c.id}>
                    <legend>{c.label}</legend>
                    <div className="il-options">
                      {c.options.map(([value, label]) => (
                        <button key={String(value)} aria-pressed={choices[i] === value} onClick={() => pick(i, value)}>
                          {label}
                        </button>
                      ))}
                    </div>
                  </fieldset>
                ))}
              </section>
              <section className="il-results" aria-live="polite">
                {run.results.map((r) => {
                  const goal = goalOf(r.id);
                  const ok = goal ? r.value <= goal.atMost : null;
                  return (
                    <div key={r.id} data-ok={ok === null ? undefined : ok}>
                      <span>{r.label}</span>
                      <b>{r.text}</b>
                      <small>
                        {goal ? (
                          <>
                            {ok ? <CircleCheck size={13} aria-label="Met:" /> : <CircleX size={13} aria-label="Not met:" />} Goal: {goal.text}
                          </>
                        ) : (
                          "No goal. Can you accept it?"
                        )}
                      </small>
                    </div>
                  );
                })}
              </section>
              <p className="il-note">{run.note}</p>
              {earlier.length > 0 && (
                <div className="build-table il-history">
                  <table>
                    <caption>What you tried before</caption>
                    <thead>
                      <tr>
                        {s.controls.map((c) => (
                          <th key={c.id} scope="col">
                            {c.label.replace(/:$/, "")}
                          </th>
                        ))}
                        {run.results.map((r) => (
                          <th key={r.id} scope="col">
                            {r.label}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {earlier.map((h) => (
                        <tr key={h}>
                          {h.split("|").map((v, i) => (
                            <td key={s.controls[i].id}>{s.controls[i].options.find(([x]) => String(x) === v)?.[1]}</td>
                          ))}
                          {s.results[h].results.map((r) => {
                            const goal = goalOf(r.id);
                            return (
                              <td key={r.id} data-ok={goal ? r.value <= goal.atMost : undefined}>
                                {r.text}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {(good || done) && (
                <section className="build-card il-why">
                  {good && (
                    <p className="il-verdict" data-ok>
                      <CircleCheck size={15} aria-hidden /> <span>{s.done}</span>
                    </p>
                  )}
                  <label className="build-field">
                    <strong>Now defend it</strong>
                    <span>{s.field}</span>
                    <textarea className="chapter-textarea" maxLength={4000} value={text} onChange={(e) => save({ ...data, text: e.target.value })} />
                  </label>
                  {!done && (
                    <button className="btn-primary" disabled={!reasoned || !good} onClick={() => save(data, true)}>
                      {reasoned ? "Compare with our answer" : "Write a sentence or two first"}
                    </button>
                  )}
                </section>
              )}
              {done && <SampleAnswer text={s.example} />}
              {done && <NextButton label={nextLabel} onClick={onNext} />}
            </>
          )}
        </>
      }
    />
  );
}
