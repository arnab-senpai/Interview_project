import { fetchJson } from "./client";

export type StepId = "ticket" | "sprint-1" | "sprint-2" | "sprint-3" | "decide" | "work";

export interface BuildModuleRef {
  id: string;
  title: string;
  ticket: string;
  open: boolean;
  minutes?: number;
  outcome?: string;
  steps?: StepId[];
  started?: boolean;
  done?: StepId[];
}

export interface BuildCourse {
  title: string;
  summary: string;
  parts: Array<{ title: string; modules: BuildModuleRef[] }>;
}

export interface Sprint {
  id: "sprint-1" | "sprint-2" | "sprint-3";
  title: string;
  goal: string;
  learn: string;
  task: string;
  hints: string[];
  expect: "loses" | "survives" | "fast";
  after: string;
  start: string;
  answer: string;
  tests: string;
}

export interface TextFieldSpec {
  id: string;
  label: string;
  hint: string;
}

export interface BuildModule {
  id: string;
  title: string;
  minutes: number;
  outcome: string;
  entry: string;
  steps: StepId[];
  ticket: {
    title: string;
    from: string;
    body: string;
    done: string[];
    codeIntro: string;
    code: string;
    predict: { question: string; options: Array<{ text: string; correct: boolean; why: string }> };
    reveal: string;
  };
  sprints: Sprint[];
  targets: { perSecond: number; saleMs: number; quietMs: number };
  decide: { intro: string; settings: Array<[number, number]>; fields: TextFieldSpec[]; example: string };
  work: {
    intro: string;
    warning: string;
    questions: TextFieldSpec[];
    look: Array<{ system: string; setting: string; text: string; url: string }>;
  };
  next: { canDo: string[]; reading: { guide: string; why: string }; lesson: { guide: string; why: string } };
  kit: string;
  rig: string;
}

/** What a learner has in one step. Which keys are used depends on the step. */
export interface StepData {
  /** ticket: the option picked */
  pick?: number;
  /** sprints: the code in the editor, and the last code that finished the sprint */
  code?: string;
  passedCode?: string;
  sawAnswer?: boolean;
  /** decide and work: one text per field */
  text?: Record<string, string>;
}

export interface StepState {
  data: StepData;
  doneAt: string | null;
  updatedAt?: string;
}

export type Progress = Partial<Record<StepId, StepState>>;

/** The failure rig's report (content/build/<module>/rig.py). */
export interface Failures {
  runs: number;
  confirmed: number;
  lost: number;
  lostRuns: number;
  wrongRuns: number;
  crashedRuns: number;
  survived: boolean;
  /** One character per run: "." nothing went wrong, "x" something did. */
  grid: string;
  example: {
    cut: number;
    confirmed: number;
    found: number;
    missing: string[];
    missingCount: number;
    wrong: string[];
    error: string | null;
    file: string;
  } | null;
}

export interface Speed {
  perSecond: number;
  quietMs: number | null;
  saleMs: number | null;
  stuck: number;
}

export interface TimelineStep {
  kind: "order" | "write" | "append" | "sync" | "confirm";
  text: string;
  placed: string[];
  confirmed: string[];
  safe: string[];
  maybe: string[];
  worst: string[];
  clock: number;
}

export interface BreakReport {
  failures: Failures;
  timeline: TimelineStep[];
  speed?: Speed;
}

export type SettingRow = Speed & { batch: number; maxWaitMs: number };

const base = (id: string) => `/api/build/modules/${encodeURIComponent(id)}`;

export const buildApi = {
  course: () => fetchJson<BuildCourse>("/api/build"),
  module: (id: string) => fetchJson<{ module: BuildModule; progress: Progress }>(base(id)),
  saveStep: (id: string, step: StepId, data: StepData, done: boolean) =>
    fetchJson<{ step: StepState }>(`${base(id)}/steps/${step}`, { method: "PUT", body: JSON.stringify({ data, done }) }),
};
