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
  /** Number the cells, and show the empty ones of a table that is still being filled. */
  indexes: boolean;
  pointers: string[];
  counts: string | null;
  /** A list whose end is the top. */
  stack: string | null;
  lists: string[];
  /** heapq lists, drawn as the trees they stand for. */
  heaps: string[];
  numbers: string[];
}

/** A linked list or a tree: objects of the code, and the arrows between them. */
export interface NodesPicture {
  kind: "nodes";
  shape: "list" | "tree" | "trie";
  value: string;
  links: string[];
  pointers: string[];
  /** The parameter of a recursive function: shows the open calls, and what each node gave back. */
  visit: string | null;
  lists: string[];
  numbers: string[];
}

/** Lists of [start, end] as bars over one line of time. */
export interface BarsPicture {
  kind: "bars";
  bars: string[];
  now: [string, string] | null;
  at: string | null;
  lists: string[];
  numbers: string[];
}

/** Every choice that a backtracking function has tried, as a tree. */
export interface TriesPicture {
  kind: "tries";
  path: string;
  /** The list of answers: a path in it is marked. */
  found: string | null;
  lists: string[];
  numbers: string[];
}

/** A map of cells. */
export interface GridPicture {
  kind: "grid";
  grid: string;
  at: [string, string] | null;
  /** A set of cells, or a dict from a cell to a number. */
  seen: string | null;
  waiting: string | null;
  /** What stands beside the rows and above the columns. */
  heads: [string, string] | null;
  /** A second grid, written small into the corners. */
  corner: string | null;
  lists: string[];
  numbers: string[];
}

/** Named nodes and the edges between them, each at a fixed place. */
export interface GraphPicture {
  kind: "graph";
  edges: string;
  spots: Record<string, [number, number]>;
  directed: boolean;
  at: string | null;
  seen: string | null;
  values: string | null;
  /** A list of edges to draw thick. */
  chosen: string | null;
  lists: string[];
  numbers: string[];
}

/** Union-find: everybody has a parent, drawn as trees. */
export interface ForestPicture {
  kind: "forest";
  parent: string;
  pointers: string[];
  lists: string[];
  numbers: string[];
}

/** Whole numbers as rows of switches. */
export interface BitsPicture {
  kind: "bits";
  bits: string[];
  width: number;
  /** A name for each switch, from left to right. */
  labels: string[];
  lists: string[];
  numbers: string[];
}

/** Objects side by side, with the calls between them. */
export interface CallsPicture {
  kind: "calls";
  caller: string;
}

/** Named places on a circle, as in consistent hashing. */
export interface RingPicture {
  kind: "ring";
  points: string;
  size: number;
  at: string | null;
  pointers: string[];
  chosen: string | null;
  lists: string[];
  numbers: string[];
}

/** A lift in its shaft. */
export interface ShaftPicture {
  kind: "shaft";
  floors: number;
  at: string;
  up: string | null;
  stops: string;
  visited: string | null;
  lists: string[];
  numbers: string[];
}

export type Picture = RowPicture | NodesPicture | BarsPicture | TriesPicture | GridPicture | GraphPicture | ForestPicture | BitsPicture | RingPicture | ShaftPicture | CallsPicture;

export type Value = null | boolean | number | string | Value[] | { [key: string]: Value };

/** A node: its value, then the number of the node behind each link. In a trie: its letters, whether a word ends there, its children. */
export type NodeRow = [Value, ...Array<number | null>];

export interface LineStep {
  line: number;
  vars: Record<string, Value>;
  changed: string[];
  /** Only for a picture of nodes: which variable is at which node, the open calls, and the answers so far. */
  nodes?: NodeRow[];
  at?: Record<string, number>;
  calls?: number[];
  gave?: Record<string, Value>;
}

/** What backend/app/content/replay.py records. */
export interface LineRecording {
  steps: LineStep[];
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
  picture: Picture;
  says: Record<string, string>;
  ask: Question | null;
  askAt: number | null;
  recording: LineRecording | CallRecording;
}

export interface Watch {
  picture: Picture;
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
