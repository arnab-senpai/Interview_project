import { useEffect, useState } from "react";

/** Seconds since a moment, ticking while `running`. */
export function useClock(since: number | null, running: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running || since === null) return;
    setNow(Date.now());
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, [since, running]);
  return since === null ? 0 : Math.max(0, Math.floor((now - since) / 1000));
}

export const clockText = (seconds: number): string => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
