import { fetchJson } from "./client";

export type StepId = "ticket" | "learn" | "sprint-1" | "sprint-2" | "sprint-3" | "decide" | "work";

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

export interface Word {
  term: string;
  meaning: string;
}

/** A small card in a row, such as one page of a file. */
export interface LaneItem {
  /** Set by a replay, so the card glides when it changes lanes. */
  id?: string;
  lines: string[];
  state: "plain" | "hot" | "good" | "bad" | "wrong" | "risk" | "gone";
  /** The customer was told. */
  bell?: boolean;
}

export interface Lane {
  title: string;
  sub: string;
  good?: boolean;
  items: LaneItem[];
}

/** One picture story (content/build/<module>/scenes.yaml). A step holds only what changes. */
export interface StorySpec {
  id: string;
  title: string;
  cast: Array<{ id: string; kind: "phone" | "server" | "memory" | "disk" | "person" | "board" | "ledger" | "shop"; name: string; sub: string; keeps: boolean }>;
  code: string;
  steps: Array<{
    say: string;
    clock: string;
    put: Record<string, string[]>;
    screen: Record<string, string>;
    file: Array<{ text: string; state: "ok" | "new" | "bad" | "skip" }> | null;
    lanes: Lane[] | null;
    focus: string[];
    /** Pieces of text, each in exactly one line of `code`. */
    lit: string[];
    cut: "power" | "wipe" | null;
  }>;
}

export interface BarsSpec {
  id: string;
  title: string;
  unit: string;
  rows: Array<{ label: string; parts: Array<{ text: string; size: number }> }>;
  note: string;
}

/** One small thing to build. It is done when its tests pass. */
export interface Task {
  id: string;
  title: string;
  body: string;
  hints: string[];
  tests: string[];
}

export interface Sprint {
  id: "sprint-1" | "sprint-2" | "sprint-3";
  title: string;
  goal: string;
  learn: string;
  tasks: Task[];
  words: Word[];
  /** Opens with the learner's own code from the sprint before. */
  carryOn: boolean;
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
  run: { button: string; unlock: string; ready: string };
  steps: StepId[];
  ticket: {
    title: string;
    from: string;
    body: string;
    story: string;
    done: string[];
    code: string;
  };
  learn: {
    title: string;
    goal: string;
    body: string;
    runIntro: string;
    check: { question: string; options: Array<{ text: string; correct: boolean; why: string }> };
    plan: { intro: string; steps: Array<{ sprint: Sprint["id"]; text: string }> };
    words: Word[];
  };
  pictures: { scenes: StorySpec[]; bars: BarsSpec[] };
  sprints: Sprint[];
  decide: { intro: string; settings: number[][]; fields: TextFieldSpec[]; example: string };
  work: {
    intro: string;
    warning: string;
    questions: TextFieldSpec[];
    look: Array<{ system: string; setting: string; text: string; url: string }>;
  };
  next: { canDo: string[]; reading: { guide: string; why: string }; lesson: { guide: string; why: string }; drills: Array<{ drill: string; title: string; why: string }> };
  kit: string;
  rig: string;
}

/** What a learner has in one step. Which keys are used depends on the step. */
export interface StepData {
  /** learn: the option picked */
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

/** A short run of the learner's own code, one step at a time. */
export interface Replay {
  steps: Array<{
    say: string;
    detail: string;
    /** The line of the learner's code that made this step happen. */
    line: number | null;
    clock: number;
    lanes: Lane[];
    /** What a failure at this moment would leave behind. */
    break?: { lanes: Lane[]; say: string; bad: boolean };
  }>;
  breakLabel?: string;
  fixLabel?: string;
  key: Array<{ text: string; bell?: boolean; state?: LaneItem["state"] }>;
}

/** What the failure rig found (content/build/<module>/rig.py, break_it). The rig writes every word; the page only draws. */
export interface Report {
  /** The sprint's goal is met. */
  done: boolean;
  ok: boolean;
  title: string;
  text?: string;
  /** One character per run: "." nothing went wrong, "x" something did. */
  grid?: { cells: string; label: string };
  chart?: Chart;
  stats?: Array<{ label: string; value: string; bad?: boolean }>;
  example?: { title: string; text: string; fileLabel?: string; file?: string } | null;
  goals?: { title: string; rows: Array<{ label: string; value: string; need: string; ok: boolean }>; note: string };
  replay?: Replay;
  /** Replaces the sprint's own closing words when the run went another way than expected. */
  after?: { title: string; text: string };
}

export interface Chart {
  title: string;
  x: string;
  unit: string;
  lines: Array<{ name: string; main: boolean; points: Array<[number, number]> }>;
  goal?: { value: number; label: string };
}

/** The table in the decision step. */
export interface SettingTable {
  head: string[];
  rows: string[][];
  note: string;
}

const base = (id: string) => `/api/build/modules/${encodeURIComponent(id)}`;

export const buildApi = {
  course: () => fetchJson<BuildCourse>("/api/build"),
  module: (id: string) => fetchJson<{ module: BuildModule; progress: Progress }>(base(id)),
  saveStep: (id: string, step: StepId, data: StepData, done: boolean) =>
    fetchJson<{ step: StepState }>(`${base(id)}/steps/${step}`, { method: "PUT", body: JSON.stringify({ data, done }) }),
};
