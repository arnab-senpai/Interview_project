import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { prepApi, type ExerciseAttempts, type ExerciseStage, type PrepExercise } from "../../api/prep";

/**
 * The judged exercises of the guide on screen and the learner's attempts at them. GuideView wraps the
 * guide body in this, so each :::exercise block can find its judge by key without new props.
 */
interface ExerciseContextValue {
  guideId: string;
  exercises: Record<string, PrepExercise>;
  attempts: ExerciseAttempts;
  recordAttempts: (key: string, stages: { base?: ExerciseStage; change?: ExerciseStage }) => void;
}

const Ctx = createContext<ExerciseContextValue | null>(null);

/** The same slug the backend gives an exercise title (backend/app/content/exercises.py). */
export function exerciseKey(title: string): string {
  return (
    title
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "exercise"
  );
}

export function ExerciseProvider({
  guideId,
  exercises,
  children,
}: {
  guideId: string;
  exercises: Record<string, PrepExercise> | undefined;
  children: React.ReactNode;
}) {
  const [attempts, setAttempts] = useState<ExerciseAttempts>({});
  const has = !!exercises && Object.keys(exercises).length > 0;
  useEffect(() => {
    setAttempts({});
    if (!has) return;
    let live = true;
    prepApi.exerciseAttempts(guideId).then(
      (r) => live && setAttempts(r.attempts),
      () => undefined, // the editor still works; nothing earlier to restore
    );
    return () => {
      live = false;
    };
  }, [guideId, has]);
  const recordAttempts = useCallback(
    (key: string, stages: { base?: ExerciseStage; change?: ExerciseStage }) => setAttempts((a) => ({ ...a, [key]: stages })),
    [],
  );
  const value = useMemo(
    () => ({ guideId, exercises: exercises ?? {}, attempts, recordAttempts }),
    [guideId, exercises, attempts, recordAttempts],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useExercise(title: string): {
  guideId: string;
  exercise: PrepExercise;
  stages: { base?: ExerciseStage; change?: ExerciseStage };
  recordAttempts: ExerciseContextValue["recordAttempts"];
} | null {
  const ctx = useContext(Ctx);
  if (!ctx) return null;
  const key = exerciseKey(title);
  const exercise = ctx.exercises[key];
  if (!exercise) return null;
  return { guideId: ctx.guideId, exercise, stages: ctx.attempts[key] ?? {}, recordAttempts: ctx.recordAttempts };
}
