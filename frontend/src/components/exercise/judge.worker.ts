/// <reference lib="webworker" />
/**
 * Runs a learner's Python in Pyodide (CPython compiled to WebAssembly), off the main thread.
 * The page sends the judge harness (backend/app/content/judge_harness.py) once, then one message
 * per Run or Submit (judge), or per failure run of a Build module (call). A run that never ends is
 * handled by the page, which terminates this worker.
 */

type PyodideLike = {
  runPython: (code: string) => unknown;
  globals: { set: (name: string, value: unknown) => void };
};

let pyodide: PyodideLike | null = null;
let harnessReady = false;

const BASE = new URL("/pyodide/", self.location.origin).href;

async function ensure(harness: string): Promise<PyodideLike> {
  if (!pyodide) {
    // The query skips copies that browsers cached while Windows servers sent this file as plain text.
    const mod = await import(/* @vite-ignore */ `${BASE}pyodide.mjs?v=2`);
    pyodide = (await mod.loadPyodide({ indexURL: BASE })) as PyodideLike;
  }
  if (!harnessReady) {
    pyodide.globals.set("_harness_source", harness);
    pyodide.runPython(
      "import sys, types\n" +
        "_m = types.ModuleType('judge_harness')\n" +
        "exec(compile(_harness_source, 'judge_harness.py', 'exec'), _m.__dict__)\n" +
        "sys.modules['judge_harness'] = _m\n" +
        "del _m, _harness_source\n",
    );
    harnessReady = true;
  }
  return pyodide;
}

self.onmessage = async (e: MessageEvent<{ id: number; harness: string; fn: "judge" | "call"; args: Record<string, unknown> }>) => {
  const { id, harness, fn, args } = e.data;
  try {
    const py = await ensure(harness);
    self.postMessage({ id, type: "ready" });
    py.globals.set("_payload", JSON.stringify(args));
    const out = py.runPython(
      "import json, judge_harness\n" + `json.dumps(judge_harness.${fn === "call" ? "call" : "judge"}(**json.loads(_payload)))\n`,
    ) as string;
    self.postMessage({ id, type: "result", result: JSON.parse(out) });
  } catch (err) {
    self.postMessage({ id, type: "failed", message: err instanceof Error ? err.message : String(err) });
  }
};
