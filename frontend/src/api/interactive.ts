import type { SceneSpec } from "./prep";
import type { StepState, Task, Word } from "./build";
import { fetchJson } from "./client";

/** A list or a string as a row of cells. Everything is the name of a variable in the code. */
export interface RowPicture {
  kind: "row";
  row: string;
  window: [string, string] | null;
  /** The second index is one past the window. */
  halfOpen: boolean;
  pointers: string[];
  counts: string | null;
  /** A list whose end is the top. */
  stack: string | null;
  lists: string[];
  numbers: string[];
}

/** Objects side by side, with the calls between them. */
export interface CallsPicture {
  kind: "calls";
  caller: string;
}

export type Value = null | boolean | number | string | Value[] | { [key: string]: Value };

/** What backend/app/content/replay.py records. */
export interface LineRecording {
  steps: Array<{ line: number; vars: Record<string, Value>; changed: string[] }>;
  value: Value;
  error: string | null;
  /** The first step that broke the lesson's rule. */
  wrong: number | null;
}

export interface CallRecording {
  events: Array<{ kind: "call" | "return" | "raise"; from: string; to: string; text: string; line: number | null; objects: Record<string, Record<string, string>> }>;
  error: string | null;
  end: Record<string, Record<string, string>>;
}

export interface Question {
  question: string;
  options: Array<{ text: string; correct: boolean; why: string }>;
}

export interface LessonExample {
  id: string;
  title: string;
  code: string;
  picture: RowPicture | CallsPicture;
  says: Record<string, string>;
  ask: Question | null;
  askAt: number | null;
  recording: LineRecording | CallRecording;
}

export interface Watch {
  picture: RowPicture | CallsPicture;
  cases: Array<{ label: string; run: string; expect: Value }>;
  rule: { var: string; valid: string; say: string } | null;
}

export interface ModelRun {
  results: Array<{ id: string; label: string; value: number; text: string }>;
  note: string;
}

export interface LessonSettings {
  controls: Array<{ id: string; label: string; hint: string; options: Array<[string | number, string]>; start: string | number }>;
  predict: Question | null;
  goals: Array<{ result: string; atMost: number; text: string }>;
  done: string;
  field: string;
  example: string;
  /** Every combination, by the chosen values joined with "|". */
  results: Record<string, ModelRun>;
}

export interface LessonStep {
  id: string;
  kind: "code" | "solo" | "bucket" | "settings" | "speak";
  title: string;
  goal: string;
  text: string;
  tasks: Task[];
  words: Word[];
  checks: string[];
  buildsOn: string | null;
  watch: Watch | null;
  after: string;
  minutes: number | null;
  plan: string;
  settings: LessonSettings | null;
  speak: { question: string; minutes: number; points: string[]; example: string } | null;
  start: string;
  answer: string;
  tests: string;
  kit: string;
}

export interface InteractiveLessonData {
  guide: string;
  minutes: number;
  skip: string;
  steps: LessonStep[];
  examples: LessonExample[];
  /** The Python that records a run, for the learner's own code. */
  recorder: string;
}

/** What a learner leaves in a step. Each kind of step uses a few of these. */
export interface LessonStepData {
  code?: string;
  passedCode?: string;
  sawAnswer?: boolean;
  /** solo: when the clock was started, and how long it took */
  startedAt?: number;
  tookSeconds?: number;
  /** bucket: what has been tried */
  tried?: string[];
  /** settings: the option picked first, the choices now, and the ones tried before */
  predicted?: number;
  choices?: Array<string | number>;
  history?: string[];
  text?: string;
  /** speak: the points ticked, once the checklist is open */
  ticked?: number[];
}

export type LessonProgress = Record<string, Omit<StepState, "data"> & { data: LessonStepData }>;

const base = (guide: string) => `/api/prep/interactive/${encodeURIComponent(guide)}`;

export const interactiveApi = {
  lesson: (guide: string) => fetchJson<{ lesson: InteractiveLessonData; scenes: Record<string, SceneSpec>; progress: LessonProgress }>(base(guide)),
  saveStep: (guide: string, step: string, data: LessonStepData, done: boolean) =>
    fetchJson<unknown>(`${base(guide)}/steps/${encodeURIComponent(step)}`, { method: "PUT", body: JSON.stringify({ data, done }) }),
};
