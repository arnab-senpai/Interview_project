import { useSyncExternalStore } from "react";

/** Focus-music preferences, remembered per browser. Playback itself never resumes on its own. */
export interface FocusPrefs {
  volume: number;
}

const KEY = "systemcraft.focus";
const DEFAULTS: FocusPrefs = { volume: 0.55 };

function read(): FocusPrefs {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return DEFAULTS;
    const p = JSON.parse(raw) as Partial<FocusPrefs>;
    return { volume: typeof p.volume === "number" ? Math.max(0, Math.min(1, p.volume)) : DEFAULTS.volume };
  } catch {
    return DEFAULTS;
  }
}

let current = read();
const listeners = new Set<() => void>();

export const getFocusPrefs = () => current;

export function setFocusPrefs(patch: Partial<FocusPrefs>) {
  current = { ...current, ...patch };
  try {
    localStorage.setItem(KEY, JSON.stringify(current));
  } catch {
    /* private mode: keep it for this tab only */
  }
  listeners.forEach((l) => l());
}

export function useFocusPrefs(): FocusPrefs {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => current,
  );
}
