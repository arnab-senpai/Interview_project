import { useSyncExternalStore } from "react";

/** Focus-session preferences, remembered per browser. Playback itself never resumes on its own. */
export interface FocusPrefs {
  volume: number;
  beats: boolean;
  rain: boolean;
  /** The moving contour background. */
  ambient: boolean;
}

const KEY = "systemcraft.focus";
const DEFAULTS: FocusPrefs = { volume: 0.55, beats: true, rain: false, ambient: false };

function read(): FocusPrefs {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return DEFAULTS;
    const p = JSON.parse(raw) as Partial<FocusPrefs>;
    return {
      volume: typeof p.volume === "number" ? Math.max(0, Math.min(1, p.volume)) : DEFAULTS.volume,
      beats: typeof p.beats === "boolean" ? p.beats : DEFAULTS.beats,
      rain: typeof p.rain === "boolean" ? p.rain : DEFAULTS.rain,
      ambient: typeof p.ambient === "boolean" ? p.ambient : DEFAULTS.ambient,
    };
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
