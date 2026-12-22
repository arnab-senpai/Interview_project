import { authStorage } from "../../api/client";

export interface JudgeTest {
  name: string;
  description: string;
  visible: boolean;
  passed: boolean;
  message: string;
  line?: number;
  group: "examples" | "tests" | "change tests";
}

export interface JudgeFinding {
  check: string;
  severity: "blocking" | "advice" | "praise";
  message: string;
}

export interface JudgeResult {
  ok: boolean;
  error: { kind: "syntax" | "runtime" | "lesson" | "tests"; message: string; line: number | null } | null;
  tests: JudgeTest[];
  findings: JudgeFinding[];
  stdout: string;
}

export interface JudgeArgs {
  prelude: string[];
  code: string;
  examples?: string;
  tests?: string;
  checks?: string[];
  change_tests?: string;
  base_code?: string | null;
}

export type Outcome<T> =
  | { kind: "result"; result: T }
  /** Stopped by the clock: the tests that had finished, and the one that was running. */
  | { kind: "timeout"; seconds: number; finished: JudgeTest[]; running: JudgeTest | null }
  | { kind: "failed"; message: string };
export type JudgeOutcome = Outcome<JudgeResult>;

/** Loads the prelude and the learner's code, then calls one function; "@Name" stands for an object by name. */
export interface CallArgs {
  prelude: string[];
  code: string;
  function: string;
  args?: unknown[];
}

export interface CallResult<T> {
  ok: boolean;
  error: { kind: "syntax" | "runtime"; message: string; line: number | null } | null;
  value: T | null;
  stdout: string;
}

/** How long learner code may run once Python is loaded. Loading itself is not counted. */
export const RUN_SECONDS = 5;

let worker: Worker | null = null;
let harness: Promise<string> | null = null;
let nextId = 1;
let loaded = false;

function getHarness(): Promise<string> {
  harness ??= fetch("/api/prep/judge-harness", {
    headers: authStorage.getToken() ? { Authorization: `Bearer ${authStorage.getToken()}` } : {},
  }).then((r) => {
    if (!r.ok) throw new Error(`Could not load the judge (${r.status})`);
    return r.text();
  });
  harness.catch(() => {
    harness = null;
  });
  return harness;
}

function getWorker(): Worker {
  worker ??= new Worker(new URL("./judge.worker.ts", import.meta.url), { type: "module" });
  return worker;
}

/** True once Python has loaded in this tab, so the UI can say "first run loads Python". */
export function pythonLoaded(): boolean {
  return loaded;
}

/**
 * Judges code in a web worker. Resolves with the harness result, a timeout (the worker is then
 * thrown away, which is the only sure way to stop an endless loop), or a failure to load.
 */
export function judge(args: JudgeArgs, onLoaded?: () => void): Promise<JudgeOutcome> {
  return run<JudgeResult>("judge", args, onLoaded);
}

/** Runs learner code inside a module's own Python, such as a failure rig, with the same limits as judge(). */
export function callPython<T>(args: CallArgs, onLoaded?: () => void): Promise<Outcome<CallResult<T>>> {
  return run<CallResult<T>>("call", args, onLoaded);
}

async function run<T>(fn: "judge" | "call", args: JudgeArgs | CallArgs, onLoaded?: () => void): Promise<Outcome<T>> {
  let source: string;
  try {
    source = await getHarness();
  } catch (e) {
    return { kind: "failed", message: e instanceof Error ? e.message : String(e) };
  }
  const w = getWorker();
  const id = nextId++;
  return new Promise<Outcome<T>>((resolve) => {
    let timer: number | undefined;
    const finished: JudgeTest[] = [];
    let running: JudgeTest | null = null;
    const done = (out: Outcome<T>) => {
      window.clearTimeout(timer);
      w.removeEventListener("message", onMessage);
      w.removeEventListener("error", onError);
      resolve(out);
    };
    const startClock = () => {
      timer = window.setTimeout(() => {
        w.terminate();
        if (worker === w) worker = null;
        loaded = false;
        done({ kind: "timeout", seconds: RUN_SECONDS, finished, running });
      }, RUN_SECONDS * 1000);
    };
    const onMessage = (e: MessageEvent) => {
      if (e.data?.id !== id) return;
      if (e.data.type === "ready") {
        loaded = true;
        onLoaded?.();
        startClock();
      } else if (e.data.type === "test") {
        if (e.data.phase === "start") running = e.data.test as JudgeTest;
        else {
          finished.push(e.data.test as JudgeTest);
          running = null;
        }
      } else if (e.data.type === "result") {
        done({ kind: "result", result: e.data.result as T });
      } else if (e.data.type === "failed") {
        done({ kind: "failed", message: String(e.data.message) });
      }
    };
    const onError = (e: ErrorEvent) => {
      w.terminate();
      if (worker === w) worker = null;
      loaded = false;
      done({ kind: "failed", message: e.message || "Python could not start in this browser" });
    };
    w.addEventListener("message", onMessage);
    w.addEventListener("error", onError);
    w.postMessage({ id, harness: source, fn, args });
  });
}
