/** Pattern lessons the learner marked as done. The plan has no task for them, so this stays in the browser; once a
 * problem of the pattern is logged, the plan stops listing the lesson anyway. */
const KEY = "systemcraft.lessonsRead.v1";

export function readLessons(): string[] {
  try {
    const v: unknown = JSON.parse(window.localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}

export function markLessonRead(guideId: string): string[] {
  const next = [...new Set([...readLessons(), guideId])];
  try {
    window.localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    /* private mode or full storage: it stays done until the page is closed */
  }
  return next;
}

/** On sign-out, so the next person on this browser starts with every lesson listed. */
export function clearLessonsRead(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    /* nothing stored */
  }
}
