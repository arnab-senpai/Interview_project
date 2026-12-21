import { fetchJson } from "./client";

export type PrepResult = "clean" | "hint" | "solution" | "failed";
export type PrepConfidence = "shaky" | "ok" | "solid";
export type PrepTrack = "lld" | "hld" | "practice";

export interface PrepPlan {
  planId: string;
  startDate: string;
  endDate: string;
  hoursPerWeek: number;
  level: "sde1" | "sde2-senior" | "staff";
  language: "python" | "java";
  /** The day a break started; null while the plan runs. */
  pausedOn?: string | null;
  /** The interview the plan aims at, if any; the length and targets fit it. */
  interviewDate?: string | null;
  /** Calendar days the 12 stages take (84 at the designed pace) and the same in weeks. */
  totalDays?: number;
  weeks?: number;
  /** Stretch problems dropped to fit the interview date. */
  problemsCut?: number;
  /** Hours a week the work needs in the time available, and whether the chosen hours cover it. */
  hoursNeeded?: number;
  fits?: boolean;
}

export interface TrackReadiness {
  coverage: number;
  quality: number | null;
  readiness: number;
  done: number;
  total: number;
  expectedByNow: number;
  behind: number;
}
export type Readiness = Record<"dsa" | "lld" | "hld", TrackReadiness>;

export interface PrepProblem {
  id: string;
  title: string;
  difficulty: "easy" | "medium" | "hard";
  tier: "core" | "stretch";
  patternId: string;
  patternTitle: string;
  url: string;
  primerId?: string | null;
  attempts?: number;
  lastResult?: PrepResult;
  lastOn?: string;
  dueOn?: string | null;
  due?: boolean;
  retired?: boolean;
}

export interface PrepTask {
  id: string;
  week: number;
  track: PrepTrack;
  kind: "study" | "problem" | "design" | "mock" | "check" | "drill";
  title: string;
  minutes: number;
  topicId: string | null;
  guideId: string | null;
  designId?: string | null;
  drillUpToWeek?: number | null;
  mockId?: string | null;
  /** For a task with no page of its own: the screen where it is done. */
  link?: "practice" | "notes" | "library-dsa" | "library-lld" | null;
  language: "python" | "java";
  javaReason: string | null;
  done?: boolean;
  doneOn?: string | null;
  confidence?: PrepConfidence | null;
}

export interface PrepCard {
  kind: "resolve" | "dsa" | "tasks";
  title: string;
  reason: string;
  minutes: number;
  problems?: Array<PrepProblem & { why?: string | null }>;
  tasks?: Array<PrepTask & { why: string | null }>;
}

/** Where a day stands: behind means a past day with work left, which carries over (nothing is lost). */
export type PrepDayState = "done" | "today" | "behind" | "upcoming" | "catchup";

export type PrepDayItem = (PrepTask & { type: "task" }) | (PrepProblem & { type: "problem"; done: boolean });

export interface PrepDay {
  day: number;
  /** "Mon".."Sun" at the designed pace; "Day N" when a stretched plan spreads a day over several dates. */
  label: string;
  title: string;
  level: "warmup" | "core" | "stretch" | null;
  note: string | null;
  catchUp: boolean;
  startDate: string;
  endDate: string;
  state: PrepDayState;
  minutes: number;
  total: number;
  left: number;
  items: PrepDayItem[];
}

export interface PrepTodayDay {
  week: number;
  day: number;
  label: string;
  title: string;
  level: PrepDay["level"];
  note: string | null;
  catchUp: boolean;
  startDate: string;
  endDate: string;
  /** Unfinished items from earlier days, and how many of them fit into today. */
  carried: number;
  carriedShown: number;
  /** When today is done: the next day with work, to get ahead. */
  ahead: { day: number; label: string; title: string; left: number; startDate: string } | null;
}

export interface PrepToday {
  date: string;
  week: number;
  minutes: number;
  plan: PrepPlan;
  readiness: Readiness;
  state: "not_started" | "active" | "finished" | "paused";
  startsOn?: string;
  pausedOn?: string;
  isBuffer: boolean;
  cards: PrepCard[];
  minutesLeft?: number;
  day?: PrepTodayDay;
  weekProgress?: {
    dsaDone: number;
    dsaTarget: number;
    tasksDone: number;
    tasksTotal: number;
    itemsDone?: number;
    itemsTotal?: number;
    days?: Array<{ day: number; label: string; state: PrepDayState; left: number; total: number; catchUp: boolean }>;
  };
  backlog?: { problems: number; tasks: number };
}

export interface PrepWeekSummary {
  week: number;
  phase: string;
  focus: string;
  dsaTarget: number;
  mixed: boolean;
  tasks: number;
  startDate?: string;
  endDate?: string;
  /** Items on the week's days (tasks and new problems) and how many are done. */
  done?: number;
  total?: number;
}

export interface PrepPlanResponse {
  plan: PrepPlan | null;
  title: string;
  defaults: { hoursPerWeek: number; level: string; language: string; bufferWeekday: number };
  weeks: PrepWeekSummary[];
  currentWeek?: number;
  readiness?: Readiness;
}

export interface PrepWeek {
  week: number;
  phase: string;
  focus: string;
  startDate: string;
  endDate: string;
  mixed: boolean;
  isCurrent: boolean;
  dsa: {
    target: number;
    done: number;
    patterns: Array<{ id: string; title: string; signal: string; primerId: string | null; problems: PrepProblem[] }>;
    pool: PrepProblem[];
  };
  tasks: PrepTask[];
  /** The week split into 7 days, with the curated split from the syllabus when there is one. */
  days: PrepDay[];
  curated: boolean;
  /** Optional extra problems for the week's patterns, beyond the ones on its days. */
  extras: PrepProblem[];
}

export interface MistakeTag {
  id: string;
  label: string;
}

export interface PrepDsa {
  patterns: Array<{ id: string; title: string; week: number; signal: string; primerId?: string | null; problems: PrepProblem[] }>;
  mistakeTags: MistakeTag[];
  mistakes: Array<MistakeTag & { count: number }>;
}

export interface AttemptLogged {
  problemId: string;
  kind: "new" | "resolve";
  result: PrepResult;
  nextDueOn: string | null;
  retired: boolean;
  insightCard?: boolean;
}

export type ShelfType = "paper" | "article" | "postmortem" | "reference";

/** Where an Engineer's shelf entry's original lives, and where it fits in the plan. */
export interface ShelfRead {
  url: string;
  type: ShelfType;
  publisher: string;
  authors: string | null;
  year: number | null;
  /** Time to read the original, not our brief. */
  minutes: number;
  topics: string[];
  designs: string[];
  weeks: number[];
}

export interface PrepGuide {
  id: string;
  title: string;
  track: "dsa" | "lld" | "hld" | "shelf";
  kind: "primer" | "chapter" | "problem" | "template" | "reading";
  /** Only on Engineer's shelf entries (track shelf, kind reading). */
  read?: ShelfRead | null;
  /** Shelf entries: the day the learner marked the original as read. */
  readOn?: string | null;
  minutes: number;
  summary: string;
  language: "python" | "java";
  javaReason: string | null;
  patternId: string | null;
  sources: Array<{ title: string; url: string | null }>;
  lastVerified: string;
  body: string;
  /** Concept scenes the body places with a ```scene fence, by id. */
  scenes?: Record<string, SceneSpec>;
  /** Judged exercises (:::exercise blocks with tests), by key: a slug of the exercise title. */
  exercises?: Record<string, PrepExercise>;
}

/** One entry on the Engineer's shelf with the learner's state. */
export interface ShelfItem extends Omit<PrepGuide, "body" | "read"> {
  read: ShelfRead;
  readOn: string | null;
  highlights: number;
  cards: number;
  notes: number;
}

/** What the browser needs to judge one exercise. Hidden tests come too: this is self-study. */
export interface PrepExercise {
  key: string;
  title: string;
  language: "python";
  /** The lesson's earlier code, one chunk per block, run before the learner's code. */
  prelude: string[];
  starter: string;
  examples: string;
  tests: string;
  checks: string[];
  /** A new requirement (Markdown), unlocked after a pass; "" when there is none. */
  change: string;
  changeTests: string;
}

export interface ExerciseFinding {
  check: string;
  severity: "blocking" | "advice" | "praise";
  message: string;
}

export interface ExerciseStage {
  attempts: number;
  everPassed: boolean;
  passedCode: string | null;
  passedWithAnswer?: boolean;
  latest?: {
    code: string;
    passed: boolean;
    testsPassed: number;
    testsTotal: number;
    findings: ExerciseFinding[];
    sawAnswer: boolean;
    at: string;
  };
}

export type ExerciseAttempts = Record<string, { base?: ExerciseStage; change?: ExerciseStage }>;

export interface SceneActor {
  id: string;
  name: string;
  note: string;
  kind: "object" | "abstract" | "caller";
  at: [number, number];
  narrowAt: [number, number] | null;
}

export interface SceneLink {
  from: string;
  to: string;
  style: "ref" | "inherits";
}

export interface SceneSend {
  from: string;
  to: string;
  label: string;
  reply: string | null;
  fail: boolean;
}

export interface SceneStep {
  say: string;
  note: string | null;
  code: number[];
  show: string[];
  hide: string[];
  link: SceneLink[];
  unlink: SceneLink[];
  set: Record<string, string>;
  focus: string[];
  fail: string[];
  send: SceneSend[];
  predict: { question: string; options: string[]; answer: number; why: string } | null;
}

/** A step-through animation of objects messaging each other (content/prep/scenes/<id>.yaml). */
export interface SceneSpec {
  id: string;
  guide: string;
  title: string;
  grid: [number, number];
  narrowGrid: [number, number] | null;
  language: "python" | "java";
  code: string;
  cast: SceneActor[];
  steps: SceneStep[];
}

export type WriteupPartId = "requirements" | "estimates" | "api" | "data" | "design" | "deep-dives";

export interface DesignPart {
  id: WriteupPartId;
  title: string;
  minutes: number;
  ask: string;
  hint: string | null;
  reference?: string;
}

export interface RubricItem {
  id: string;
  part: WriteupPartId;
  text: string;
}

export interface PrepDesign {
  id: string;
  title: string;
  minutes: number;
  level: string;
  prompt: string;
  parts: DesignPart[];
  rubric: RubricItem[];
  sources: Array<{ title: string; url: string | null }>;
  lastVerified: string;
}

export interface WriteupSummary {
  id: string;
  designId: string;
  writtenOn: string;
  seconds: number;
  score: number | null;
  ticks: string[] | null;
  confidence: PrepConfidence | null;
}

export interface Writeup extends WriteupSummary {
  answers: Record<WriteupPartId, string>;
  design: PrepDesign | null;
  taskId?: string | null;
}

export interface DrillOption { id: string; title: string }
export interface DrillSession {
  id: string;
  upToWeek: number;
  taskId: string | null;
  items: Array<{ itemId: string; prompt: string; options: DrillOption[] }>;
}
export interface DrillAnswer {
  itemId: string;
  correct: boolean;
  pattern: string;
  patternTitle: string;
  why: string;
  problem: PrepProblem | null;
  primerId: string | null;
  answered: number;
  total: number;
  summary?: { right: number; total: number; seconds: number; confidence: PrepConfidence };
}
export interface DrillMiss { itemId: string; prompt: string; answeredOn: string; chose: string; pattern: string; why: string; primerId: string | null }
export interface DrillStats {
  patterns: Array<{ patternId: string; title: string; week: number; answered: number; right: number; avgSeconds: number | null }>;
  misses: DrillMiss[];
}
export interface JournalEntry {
  problem: PrepProblem;
  attemptedOn: string;
  result: PrepResult;
  minutes: number;
  mistake: string | null;
  note: string | null;
  nextDueOn: string | null;
  retired: boolean;
}
export interface MistakeJournal {
  total: number;
  groups: Array<{ id: string; label: string; count: number; entries: JournalEntry[] }>;
  byPattern: Array<{ pattern: string; count: number }>;
  drillMisses: DrillMiss[];
}
export type RoundKind = "dsa" | "lld" | "hld";
export interface RoundScores { scores: Record<string, number>; note: string | null }
export interface MockRound {
  id: string;
  kind: RoundKind;
  minutes: number;
  prompt: string;
  problem: PrepProblem | null;
  rubric: Array<{ id: string; label: string; look: string }>;
  self: RoundScores | null;
  peer: RoundScores | null;
}
export interface MockRun {
  id?: string;
  mockId: string;
  title: string;
  summary: string;
  week: number;
  startedOn: string;
  finished: boolean;
  rounds: MockRound[];
  reviewer: string | null;
  shareToken?: string;
  learner?: string;
  score?: { self: number | null; peer: number | null; confidence: PrepConfidence | null };
}
export interface MockOverview {
  id: string;
  title: string;
  summary: string;
  week: number;
  rounds: Array<{ id: string; kind: RoundKind; minutes: number }>;
  task: PrepTask | null;
  runs: Array<{ id: string; startedOn: string; finished: boolean; score: NonNullable<MockRun["score"]> }>;
}

export interface MockSummary {
  id: string;
  title: string;
  summary: string;
  week: number;
  minutes: number;
  runs: MockOverview["runs"];
}

const j = (body: unknown) => JSON.stringify(body);

export const prepApi = {
  mistakes: () => fetchJson<MistakeJournal>("/api/prep/mistakes"),
  drillStats: () => fetchJson<DrillStats>("/api/prep/drills/stats"),
  startDrill: (body: { taskId?: string; upToWeek?: number }) =>
    fetchJson<DrillSession>("/api/prep/drills/sessions", { method: "POST", body: j(body) }),
  answerDrill: (sid: string, itemId: string, chosen: string, ms: number) =>
    fetchJson<DrillAnswer>(`/api/prep/drills/sessions/${encodeURIComponent(sid)}/answers`, { method: "POST", body: j({ itemId, chosen, ms }) }),
  mock: (id: string) => fetchJson<MockOverview>(`/api/prep/mocks/${encodeURIComponent(id)}`),
  startMock: (id: string) => fetchJson<MockRun>(`/api/prep/mocks/${encodeURIComponent(id)}/runs`, { method: "POST" }),
  mockRun: (id: string) => fetchJson<MockRun>(`/api/prep/mock-runs/${encodeURIComponent(id)}`),
  scoreRound: (runId: string, roundId: string, body: RoundScores) =>
    fetchJson<MockRun>(`/api/prep/mock-runs/${encodeURIComponent(runId)}/rounds/${encodeURIComponent(roundId)}`, { method: "PUT", body: j(body) }),
  review: (token: string) => fetchJson<MockRun>(`/api/mock-review/${encodeURIComponent(token)}`),
  scoreAsReviewer: (token: string, roundId: string, body: RoundScores & { reviewer: string }) =>
    fetchJson<MockRun>(`/api/mock-review/${encodeURIComponent(token)}/rounds/${encodeURIComponent(roundId)}`, { method: "PUT", body: j(body) }),
  design: (id: string) =>
    fetchJson<PrepDesign & { task: PrepTask | null; writeups: WriteupSummary[] }>(`/api/prep/designs/${encodeURIComponent(id)}`),
  submitWriteup: (id: string, answers: Partial<Record<WriteupPartId, string>>, seconds: number) =>
    fetchJson<Writeup>(`/api/prep/designs/${encodeURIComponent(id)}/writeups`, {
      method: "POST",
      body: JSON.stringify({ answers, seconds }),
    }),
  writeup: (id: string) => fetchJson<Writeup>(`/api/prep/writeups/${encodeURIComponent(id)}`),
  gradeWriteup: (id: string, ticks: string[]) =>
    fetchJson<Writeup>(`/api/prep/writeups/${encodeURIComponent(id)}/grade`, { method: "PUT", body: JSON.stringify({ ticks }) }),
  guides: () => fetchJson<{ guides: Array<Omit<PrepGuide, "body">> }>("/api/prep/guides"),
  /** The Engineer's shelf, or only the entries for one chapter (topic id or chapter guide id) or timed design. */
  shelf: (forRef?: string) =>
    fetchJson<{ items: ShelfItem[] }>(`/api/prep/shelf${forRef ? `?for=${encodeURIComponent(forRef)}` : ""}`),
  setShelfRead: (guideId: string, read: boolean) =>
    fetchJson<{ id: string; readOn: string | null }>(`/api/prep/shelf/${encodeURIComponent(guideId)}/read`, {
      method: "PUT",
      body: JSON.stringify({ read }),
    }),
  mocks: () => fetchJson<{ mocks: MockSummary[] }>("/api/prep/mocks"),
  guide: (id: string) => fetchJson<PrepGuide>(`/api/prep/guides/${encodeURIComponent(id)}`),
  exerciseAttempts: (guideId: string) =>
    fetchJson<{ attempts: ExerciseAttempts }>(`/api/prep/guides/${encodeURIComponent(guideId)}/exercises`),
  logExerciseAttempt: (
    guideId: string,
    key: string,
    body: {
      stage: "base" | "change";
      code: string;
      passed: boolean;
      testsPassed: number;
      testsTotal: number;
      findings: ExerciseFinding[];
      sawAnswer: boolean;
    },
  ) =>
    fetchJson<{ key: string; attempts: { base?: ExerciseStage; change?: ExerciseStage } }>(
      `/api/prep/guides/${encodeURIComponent(guideId)}/exercises/${encodeURIComponent(key)}/attempts`,
      { method: "POST", body: JSON.stringify(body) },
    ),
  plan: () => fetchJson<PrepPlanResponse>("/api/prep/plan"),
  savePlan: (body: Partial<Pick<PrepPlan, "startDate" | "hoursPerWeek" | "level" | "language" | "interviewDate">>) =>
    fetchJson<PrepPlan>("/api/prep/plan", { method: "PUT", body: JSON.stringify(body) }),
  pause: () => fetchJson<PrepPlan>("/api/prep/plan/pause", { method: "POST" }),
  resume: () => fetchJson<PrepPlan>("/api/prep/plan/resume", { method: "POST" }),
  replan: () => fetchJson<{ plan: PrepPlan; movedWeeks: number; week: number }>("/api/prep/plan/replan", { method: "POST" }),
  today: () => fetchJson<PrepToday>("/api/prep/today"),
  week: (n?: number) => fetchJson<PrepWeek>(`/api/prep/week${n ? `?n=${n}` : ""}`),
  dsa: () => fetchJson<PrepDsa>("/api/prep/dsa"),
  tasks: (track?: PrepTrack) => fetchJson<{ tasks: PrepTask[] }>(`/api/prep/tasks${track ? `?track=${track}` : ""}`),
  logAttempt: (problemId: string, body: { minutes: number; result: PrepResult; mistake?: string | null; note?: string | null }) =>
    fetchJson<AttemptLogged>(`/api/prep/problems/${encodeURIComponent(problemId)}/attempts`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  setTask: (taskId: string, body: { done: boolean; confidence?: PrepConfidence | null; note?: string | null }) =>
    fetchJson<{ taskId: string; done: boolean }>(`/api/prep/tasks/${encodeURIComponent(taskId)}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
};
