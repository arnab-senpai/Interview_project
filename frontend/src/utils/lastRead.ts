/** Where the reader last was in a guide, kept in this browser so Today can offer "Continue". */
export interface LastRead {
  guideId: string;
  title: string;
  section: string;
  index: number;
  count: number;
  /** Local date (YYYY-MM-DD) of the visit. */
  on: string;
}

const KEY = "systemcraft.lastRead.v1";

export function localDate(d = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export function readLastRead(): LastRead | null {
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return null;
    const v = JSON.parse(raw) as LastRead;
    return v && typeof v.guideId === "string" ? v : null;
  } catch {
    return null;
  }
}

export function saveLastRead(v: Omit<LastRead, "on">): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ ...v, on: localDate() }));
  } catch {
    /* private mode or full storage: Continue falls back to the plan order */
  }
}

/** Forget the place on sign-out, so the next person on this browser does not get someone else's "Continue". */
export function clearLastRead(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    /* nothing stored */
  }
}
