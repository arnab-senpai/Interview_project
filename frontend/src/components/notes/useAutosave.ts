import { useCallback, useEffect, useRef, useState } from "react";

export type SaveStatus = "idle" | "pending" | "saving" | "saved" | "error";

/**
 * Save a value a short pause after the last change, and again on leave.
 * schedule(v) queues v; flush() saves now. Pending text is saved when the tab is hidden or the component unmounts.
 */
export function useAutosave<T>(save: (value: T) => Promise<void>, delay = 800) {
  const [status, setStatus] = useState<SaveStatus>("idle");
  const saveRef = useRef(save);
  saveRef.current = save;
  const pending = useRef<{ value: T } | null>(null);
  const timer = useRef<number | null>(null);
  const inFlight = useRef<Promise<void> | null>(null);

  const flush = useCallback(async (): Promise<void> => {
    if (timer.current !== null) {
      window.clearTimeout(timer.current);
      timer.current = null;
    }
    // One save at a time; a change made during a save goes out right after it.
    if (inFlight.current) await inFlight.current.catch(() => undefined);
    const next = pending.current;
    if (!next) return;
    pending.current = null;
    setStatus("saving");
    const run = saveRef.current(next.value);
    inFlight.current = run;
    try {
      await run;
      setStatus(pending.current ? "pending" : "saved");
    } catch (e) {
      // Keep the text so the next change or a retry sends it again.
      if (!pending.current) pending.current = next;
      setStatus("error");
      throw e;
    } finally {
      inFlight.current = null;
    }
  }, []);

  const schedule = useCallback(
    (value: T) => {
      pending.current = { value };
      setStatus("pending");
      if (timer.current !== null) window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => void flush().catch(() => undefined), delay);
    },
    [delay, flush],
  );

  /** Forget anything queued, for when the note it belonged to is gone. */
  const cancel = useCallback(() => {
    if (timer.current !== null) window.clearTimeout(timer.current);
    timer.current = null;
    pending.current = null;
    setStatus("idle");
  }, []);

  useEffect(() => {
    const onHide = () => {
      if (document.visibilityState === "hidden") void flush().catch(() => undefined);
    };
    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("pagehide", onHide);
    return () => {
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("pagehide", onHide);
      void flush().catch(() => undefined);
    };
  }, [flush]);

  return { status, schedule, flush, cancel, hasPending: () => pending.current !== null };
}

export function saveStatusText(status: SaveStatus): string {
  switch (status) {
    case "pending":
    case "saving":
      return "Saving…";
    case "saved":
      return "Saved";
    case "error":
      return "Couldn't save. Retrying when you type again.";
    default:
      return "Saves as you type";
  }
}
