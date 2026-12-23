import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { ArrowLeft, ChevronDown, CircleCheck } from "lucide-react";
import { interactiveApi, type InteractiveLessonData, type LessonProgress, type LessonStep, type LessonStepData } from "../../api/interactive";
import type { SceneSpec } from "../../api/prep";
import { BucketStep } from "./BucketStep";
import { CodeStep } from "./CodeStep";
import { SettingsStep } from "./SettingsStep";
import { SpeakStep } from "./SpeakStep";
import "./interactive.css";

export interface StepProps {
  lesson: InteractiveLessonData;
  scenes: Record<string, SceneSpec>;
  step: LessonStep;
  progress: LessonProgress;
  data: LessonStepData;
  done: boolean;
  save: (data: LessonStepData, done?: boolean) => void;
  onNext: () => void;
  /** Empty on the last step. */
  nextLabel: string;
  /** What to do after the last step, such as problems to solve. */
  finale: ReactNode;
}

const VIEW = { code: CodeStep, solo: CodeStep, bucket: BucketStep, settings: SettingsStep, speak: SpeakStep };

/** A guide as a lesson to do: short steps, each with something beside the text to run, change or answer. */
export default function InteractiveLesson({ guideId, title, onBack, onText, finale }: { guideId: string; title: string; onBack: () => void; onText: (layer: "learn" | "notes") => void; finale?: ReactNode }) {
  const [lesson, setLesson] = useState<InteractiveLessonData | null>(null);
  const [scenes, setScenes] = useState<Record<string, SceneSpec>>({});
  const [progress, setProgress] = useState<LessonProgress>({});
  const [step, setStep] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [unsaved, setUnsaved] = useState(false);
  // On phones the list of steps stays folded behind one line.
  const [stepsOpen, setStepsOpen] = useState(false);
  const timers = useRef<Record<string, number>>({});
  const pending = useRef<Record<string, { data: LessonStepData; done: boolean }>>({});

  useEffect(() => {
    let live = true;
    interactiveApi.lesson(guideId).then(
      (r) => {
        if (!live) return;
        setLesson(r.lesson);
        setScenes(r.scenes);
        setProgress(r.progress);
        setStep((r.lesson.steps.find((s) => !r.progress[s.id]?.doneAt) ?? r.lesson.steps[0]).id);
      },
      (e) => live && setError(String(e?.message ?? e)),
    );
    return () => {
      live = false;
    };
  }, [guideId]);

  const send = useCallback(
    (id: string) => {
      const p = pending.current[id];
      window.clearTimeout(timers.current[id]);
      if (!p) return;
      delete pending.current[id];
      interactiveApi.saveStep(guideId, id, p.data, p.done).then(
        () => setUnsaved(Object.keys(pending.current).length > 0),
        () => {
          // Keep it for the next save, unless something newer is already waiting.
          pending.current[id] ??= p;
          setUnsaved(true);
        },
      );
    },
    [guideId],
  );
  // Leaving the lesson sends whatever the typing delay was still holding.
  useEffect(() => () => Object.keys(pending.current).forEach(send), [send]);

  const text = (
    <div className="il-layers">
      <button className="link-btn" onClick={() => onText("learn")}>
        Read it as text
      </button>
      <button className="link-btn" onClick={() => onText("notes")}>
        Interview notes
      </button>
    </div>
  );
  if (error) {
    return (
      <div className="learn-home plan-page learn-loading">
        Couldn't load this lesson: {error} {text}
      </div>
    );
  }
  if (!lesson || !step) return <div className="learn-home plan-page learn-loading">Loading…</div>;

  const index = lesson.steps.findIndex((s) => s.id === step);
  const now = lesson.steps[index];
  const next = lesson.steps[index + 1];
  const last = lesson.steps[lesson.steps.length - 1];
  const doneCount = lesson.steps.filter((s) => progress[s.id]?.doneAt).length;
  const save = (data: LessonStepData, done = false) => {
    setProgress((p) => ({ ...p, [step]: { data, doneAt: p[step]?.doneAt ?? (done ? new Date().toISOString() : null) } }));
    pending.current[step] = { data, done: done || !!pending.current[step]?.done };
    window.clearTimeout(timers.current[step]);
    if (done) send(step);
    else timers.current[step] = window.setTimeout(() => send(step), 800);
  };
  const View = VIEW[now.kind];
  const goTo = (id: string) => {
    setStep(id);
    setStepsOpen(false);
  };
  return (
    <div className="build-shell il-shell">
      <nav className="build-rail" aria-label="Steps in this lesson">
        <button className="link-btn build-back" onClick={onBack}>
          <ArrowLeft size={13} aria-hidden /> Back
        </button>
        <h1>{title}</h1>
        <button className="il-steps-btn" aria-expanded={stepsOpen} aria-controls="il-steps" onClick={() => setStepsOpen(!stepsOpen)}>
          Step {index + 1} of {lesson.steps.length} <ChevronDown size={16} aria-hidden />
        </button>
        <div className="il-steps" id="il-steps" data-open={stepsOpen}>
        <div className="build-progress" role="progressbar" aria-valuemin={0} aria-valuemax={lesson.steps.length} aria-valuenow={doneCount} aria-label="Steps done">
          <span style={{ width: `${(doneCount / lesson.steps.length) * 100}%` }} />
        </div>
        <ol>
          {lesson.steps.map((s, i) => (
            <li key={s.id}>
              <button aria-current={s.id === step ? "step" : undefined} onClick={() => goTo(s.id)} data-done={!!progress[s.id]?.doneAt}>
                <span className="build-n">{progress[s.id]?.doneAt ? <CircleCheck size={15} aria-label="done" /> : i + 1}</span>
                <span>{s.title}</span>
              </button>
            </li>
          ))}
        </ol>
        {doneCount === 0 && index === 0 && (
          <p className="il-skip">
            {lesson.skip}{" "}
            <button className="link-btn" onClick={() => goTo(last.id)}>
              Go there
            </button>
          </p>
        )}
        {text}
        </div>
        {unsaved && <p className="build-unsaved">Not saved yet. Your next change tries again.</p>}
      </nav>
      <div className="build-pane" key={step}>
        <View
          lesson={lesson}
          scenes={scenes}
          step={now}
          progress={progress}
          data={progress[step]?.data ?? {}}
          done={!!progress[step]?.doneAt}
          save={save}
          onNext={() => next && setStep(next.id)}
          nextLabel={next ? `Next: ${next.title}` : ""}
          finale={finale}
        />
      </div>
    </div>
  );
}
