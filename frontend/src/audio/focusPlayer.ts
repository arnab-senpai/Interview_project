import { useSyncExternalStore } from "react";
import { FocusAudio } from "./lofiEngine";
import { getFocusPrefs, type FocusPrefs } from "../utils/focusPrefs";

/**
 * One player for the whole app. It is created on the first press of Play, so a
 * learner who never uses it pays nothing (no AudioContext, no CPU). It never
 * starts on page load: browsers block that, and a study tool should not surprise.
 */
let engine: FocusAudio | null = null;
let playing = false;
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

export async function playFocus() {
  engine ??= new FocusAudio();
  engine.setVolume(getFocusPrefs().volume);
  playing = true;
  emit();
  try {
    await engine.play();
  } catch {
    playing = false;
    emit();
  }
}

export async function pauseFocus() {
  playing = false;
  emit();
  await engine?.pause();
}

export function toggleFocus() {
  return playing ? pauseFocus() : playFocus();
}

export function applyFocusPrefs(p: FocusPrefs) {
  if (!engine) return;
  engine.setVolume(p.volume);
}

export function useFocusPlaying() {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => playing,
  );
}
