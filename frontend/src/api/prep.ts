import { fetchBlob, fetchJson } from "./client";

export type PrepResult = "clean" | "hint" | "solution" | "failed";
export type PrepConfidence = "shaky" | "ok" | "solid";
export type PrepTrack = "lld" | "hld" | "practice";

export type TrackLevel = "new" | "rusty" | "comfortable";
export type TrackLevels = Partial<Record<"dsa" | "lld" | "hld", TrackLevel>>;

export type TargetLevel = "sde1" | "sde2" | "senior";

/** What a plan holds (or leaves out): counts per track and the minutes they take. */
export interface PlanCounts {
  patterns: number;
  problems: number;
  lldLessons: number;
  lldProblems: number;
  hldLessons: number;
  designs: number;
  mocks: number;
  drills: number;
  minutes: number;
}

/** The plan's answers and what its timeline holds. There is no interview date: the learner picks a timeline. */
export interface PlanFit {
  /** The level the learner is interviewing for: it decides which topics are in every plan. */
  level: TargetLevel;
  startDate: string;
  endDate: string;
  /** The timeline the learner picked, in weeks (3 to 26). */
  timelineWeeks: number;
  /** Time on a usual weekday and weekend day, in minutes; hoursPerWeek is the week's total. */
  weekdayMinutes: number;
  weekendMinutes: number;
  hoursPerWeek: number;
  trackLevels: TrackLevels;
  /** Weeks on the calendar: the timeline, plus a short first week when the start is after a Monday. */
  weeks: number;
  totalDays: number;
  shortFirstWeek: boolean;
  /** False when even the essentials need more time than the learner has; weekdayMinutesNeeded would fit them. */
  fits: boolean;
  weekdayMinutesNeeded: number;
  includes: PlanCounts;
  leftOut: PlanCounts;
  skipped: PlanCounts;
}

export interface PrepPlan extends PlanFit {
  planId: string;
  /** The day a break started; null while the plan runs. */
  pausedOn?: string | null;
  /** Days a week the learner means to study: the weekly rhythm's goal. */
  studyDays?: number;
}

export interface LeftOutItem {
  kind: "problems" | "task";
  id: string;
  track: "dsa" | "lld" | "hld" | "practice";
  title: string;
  count?: number;
  wholePattern?: boolean;
  taskKind?: string;
}

export interface PlanPreview extends PlanFit {
  leftOutItems: LeftOutItem[];
}

export interface PlanAnswers {
  startDate: string;
  timelineWeeks: number;
  weekdayMinutes: number;
  weekendMinutes: number;
  trackLevels: TrackLevels;
  level: TargetLevel;
  /** Days a week they mean to study; the weekly rhythm counts against it. */
  studyDays?: number;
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
  /** Null while the pattern is hidden: in mocks, checks and mixed practice it shows once the attempt is logged. */
  patternId: string | null;
  patternTitle: string | null;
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
  /** A short lesson that stands in for several longer ones in short timelines. */
  short?: boolean;
  track: PrepTrack;
  kind: "study" | "problem" | "design" | "mock" | "check" | "drill";
  title: string;
  minutes: number;
  topicId: string | null;
  guideId: string | null;
  designId?: string | null;
  drillUpToWeek?: number | null;
  mockId?: string | null;
  checkId?: string | null;
  machineId?: string | null;
  repairId?: string | null;
  /** For a task with no page of its own: the screen where it is done. */
  link?: "practice" | "notes" | "stories" | "library-dsa" | "library-lld" | null;
  language: "python" | "java";
  javaReason: string | null;
  /** The title cut to its subject, for a row of the week. */
  label?: string;
  /** On today's work: what the lesson is about. */
  summary?: string;
  done?: boolean;
  doneOn?: string | null;
  confidence?: PrepConfidence | null;
}

export interface PatternLesson {
  guideId: string;
  patternId: string;
  title: string;
  summary: string;
  minutes: number;
}

export interface PrepCard {
  kind: "resolve" | "dsa" | "tasks";
  title: string;
  reason: string;
  minutes: number;
  problems?: Array<PrepProblem & { why?: string | null }>;
  /** Pattern lessons to read before the new problems, for patterns not tried yet. */
  lessons?: PatternLesson[];
  tasks?: Array<PrepTask & { why: string | null }>;
  /** Re-solve card only: due re-solves beyond today's two, and the day they would all be cleared. */
  waiting?: number;
  clearsOn?: string | null;
}

/** Where a day stands: behind means a past day with work left, which carries over (nothing is lost). */
export type PrepDayState = "done" | "today" | "behind" | "upcoming" | "catchup" | "off";

export type PrepDayItem = (PrepTask & { type: "task" }) | (PrepProblem & { type: "problem"; done: boolean });

export interface PrepDay {
  day: number;
  /** "Mon".."Sun". */
  label: string;
  title: string;
  level: "warmup" | "core" | "stretch" | null;
  note: string | null;
  catchUp: boolean;
  /** The time the learner has that day for new work; 0 on a day they keep free. */
  studyMinutes: number;
  /** Lessons of the patterns that start on this day; their minutes are part of the day's. */
  lessons: PatternLesson[];
  /** A mock with a round on this day; a long one is split over several days. */
  mock: { taskId: string; part: number; parts: number; minutes: number } | null;
  /** Before the plan starts (a short first week), and the plan's last day, kept for rest. */
  off?: boolean;
  rest?: boolean;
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
  /** Up to five of the earlier items that did not fit into today, each with the day it comes from. */
  waiting: Array<PrepDayItem & { why: string }>;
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
  /** When the plan's last week has passed: what is still open, and the finish date if the learner takes more time. */
  unfinished?: { items: number; problems: number; tasks: number; titles: string[]; newEndDate: string | null };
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
  /** True when this is the 20-minute version of today. */
  short?: boolean;
  rhythm?: PrepRhythm;
  pace?: PrepPace;
  welcomeBack?: PrepWelcomeBack | null;
}

/** Study days this week against the learner's own goal; replaces the daily streak. */
export interface PrepRhythm {
  goal: number;
  thisWeek: number;
  weeksInARow: number;
  metThisWeek: boolean;
}

export type CheckinChoice = "push" | "trim" | "add_time";

export interface PrepCheckinOption {
  choice: CheckinChoice;
  weeks: number;
  endDate: string;
  weekdayMinutes: number;
  weekendMinutes: number;
  drops: PlanCounts;
  dropsItems: number;
  adds: number;
  /** Whether what is left fits, and how full a weekday gets. */
  fits: boolean;
  dayMinutes: number;
}

export interface PrepPlanChange {
  id: number;
  kind: string;
  createdAt: string;
  before: Record<string, unknown>;
}

/** Where the learner is against the suggested pace. Nothing is ever overdue. */
export interface PrepPace {
  state: "on_pace" | "ahead" | "a_little_behind" | "behind";
  lagDays: number;
  lagItems: number;
  aheadItems: number;
  remainingMinutes: number;
  projectedFinish: string | null;
  endDate: string;
  checkin: { weeks: number; newWeek: boolean; options: PrepCheckinOption[] } | null;
  lastChange: PrepPlanChange | null;
}

export interface PrepWelcomeBack {
  daysAway: number;
  lastActive: string;
  reviewCards: number;
  problem: PrepProblem | null;
  minutes: number;
}

export interface PrepWeekSummary {
  week: number;
  phase: string;
  /** The week's DSA patterns; also names its first LLD and system design subjects. */
  focus: string;
  also?: string;
  dsaTarget: number;
  mixed: boolean;
  tasks: number;
  /** The first week when the plan starts after a Monday. */
  short?: boolean;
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
  levels: Array<{ id: TargetLevel; label: string; line: string }>;
  weeks: PrepWeekSummary[];
  /** Timelines setup offers, with the daily time it suggests for each. */
  timelines: Array<{ weeks: number; weekdayMinutes: number; weekendMinutes: number }>;
  currentWeek?: number;
  readiness?: Readiness;
  pace?: PrepPace;
  rhythm?: PrepRhythm;
}

export interface PrepWeek {
  week: number;
  phase: string;
  focus: string;
  also?: string;
  startDate: string;
  endDate: string;
  mixed: boolean;
  /** The first week when the plan starts after a Monday; weeks is how many the plan has. */
  short?: boolean;
  weeks?: number;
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
  /** Problems of the week's patterns that the timeline leaves out: optional, for spare time. */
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

/** One line of the Library: a pattern, lesson, problem or timed design, with its week in the learner's plan. */
export interface CourseItem {
  id: string;
  track: "dsa" | "lld" | "hld" | "design" | "cs" | "behavioral";
  kind: "pattern" | "lesson" | "problem" | "design";
  title: string;
  summary: string;
  /** Null when the learner's plan leaves it out. */
  week: number | null;
  /** Patterns count problems; everything else has minutes. */
  solved?: number;
  total?: number;
  minutes?: number;
  done?: boolean;
  /** System design: how far along the request's path the lesson sits. */
  layer?: number | null;
  guideId?: string | null;
  topicId?: string | null;
  designId?: string | null;
  machineId?: string | null;
}

export interface PrepCourse {
  hasPlan: boolean;
  weeks: number;
  /** 0 before the plan starts, one past the last week after it ends, null without a plan. */
  currentWeek: number | null;
  items: CourseItem[];
}

export interface AttemptLogged {
  /** The problem's pattern, to show once the attempt is in. */
  patternTitle: string | null;
  problemId: string;
  kind: "new" | "resolve";
  result: PrepResult;
  nextDueOn: string | null;
  retired: boolean;
  insightCard?: boolean;
}

/** An outside reading the app no longer has a brief on. Notes, highlights and cards made on it still link to it. */
export interface RetiredReading {
  id: string;
  title: string;
  url: string;
  retired: true;
}

export interface PrepGuide {
  id: string;
  title: string;
  track: "dsa" | "lld" | "hld" | "behavioral" | "cs";
  kind: "primer" | "chapter" | "problem" | "template";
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
  /** There is also an interactive lesson (/api/prep/interactive). */
  interactive?: boolean;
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
  /** Only once a write-up is in. */
  followUps: FollowUp[];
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
  /** How many patterns the drill draws from: the ones the learner's plan has reached. */
  patterns?: number;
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
export type RoundKind = "dsa" | "lld" | "hld" | "behavioral";
export interface RoundScores { scores: Record<string, number>; note: string | null }
export interface MockRound {
  id: string;
  kind: RoundKind;
  minutes: number;
  prompt: string;
  problem: PrepProblem | null;
  /** The six parts of a design round. */
  parts: AnswerPart[] | null;
  answer: WrittenAnswer | null;
  /** Hints, follow-ups and a sample answer: for the interviewer at once, for the learner after scoring. */
  guide: MockGuide | null;
  rubric: Array<{ id: string; label: string; look: string }>;
  self: RoundScores | null;
  peer: RoundScores | null;
}
export interface AnswerPart { id: WriteupPartId; title: string; minutes: number; ask: string; hint?: string | null }
/** What the learner wrote: code or text, or a design's six parts, and the seconds spent on it. */
export interface WrittenAnswer { text?: string; parts?: Partial<Record<WriteupPartId, string>>; seconds: number }

export interface StoryBank {
  target: number;
  ready: number;
  prompts: Array<{ id: string; label: string; ask: string }>;
  stories: Array<{
    id: string;
    title: string;
    asked: string[];
    /** Where to look for this story in everyday work. */
    find: string;
    values: Partial<Record<"amazon" | "atlassian", string[]>>;
    answers: Record<string, string>;
    ready: boolean;
    started: boolean;
  }>;
}

export interface FollowUp { ask: string; strong: string }
export interface MockGuide {
  strong: string[];
  hints: string[];
  followUps: FollowUp[];
  sample: { parts: Record<WriteupPartId, string> | null; overview: string | null; code: string | null; notes: string | null } | null;
}

export interface CheckRunSummary { id: string; startedOn: string; finished: boolean; seconds: number | null; confidence: PrepConfidence | null }
export interface CheckOverview {
  /** In the Practice lists: the week of the learner's plan that holds it, null when the plan leaves it out. */
  planWeek?: number | null;
  id: string;
  title: string;
  summary: string;
  minutes: number;
  /** A full online assessment, as opposed to a baseline or checkpoint. */
  assessment: boolean;
  /** What the learner wanted to do differently after their last assessment. */
  lastNote: string | null;
  items: Array<{ id: string; kind: CheckItem["kind"]; minutes: number; title: string | null; difficulty: string | null }>;
  task: PrepTask | null;
  runs: CheckRunSummary[];
}
export interface CheckItem {
  id: string;
  kind: "problem" | "memory" | "design";
  minutes: number;
  title: string | null;
  prompt: string | null;
  designId: string | null;
  parts: AnswerPart[] | null;
  problem: PrepProblem | null;
  answer: WrittenAnswer | null;
  result: PrepResult | null;
}
export interface CheckRun {
  id: string;
  checkId: string;
  title: string;
  summary: string;
  minutes: number;
  startedOn: string;
  startedAt: string;
  finished: boolean;
  seconds: number | null;
  items: CheckItem[];
  /** What to do with the result; only once it is finished. */
  after: string | null;
  assessment: boolean;
  /** Where the time went, once an assessment is finished. */
  review: string[] | null;
  note: string | null;
  confidence: PrepConfidence | null;
}

export interface RepairRunSummary {
  id: string;
  startedOn: string;
  startedAt: string;
  /** Set once the learner has stopped the clock. */
  seconds: number | null;
  stopped: boolean;
  finished: boolean;
  result: { fixed: string[]; brokeOther: boolean; note: string } | null;
  confidence: PrepConfidence | null;
}
/** A broken project to download and repair in your own editor. */
export interface RepairOverview {
  /** In the Practice lists: the week of the learner's plan that holds it, null when the plan leaves it out. */
  planWeek?: number | null;
  id: string;
  title: string;
  summary: string;
  minutes: number;
  bugCount: number;
  failingCount: number;
  task: PrepTask | null;
  runs: RepairRunSummary[];
}
export interface RepairBug {
  id: string;
  title: string;
  file: string;
  tests: string[];
  cause: string;
  find: string;
  fix: string;
  trap: string;
  ask: string;
}
export interface RepairRun extends RepairRunSummary {
  projectId: string;
  title: string;
  minutes: number;
  tickets: string;
  /** The hidden tests, the bugs and the reference fix: only once the clock has stopped. */
  hidden: string | null;
  bugs: RepairBug[] | null;
  diffs: Array<{ file: string; diff: string }> | null;
}

export interface MachineResults {
  must?: { passed: number; total: number };
  hidden?: { passed: number; total: number };
  surprise?: { passed: number; total: number };
  /** Seconds on the clock when every must-have first passed. */
  mustSeconds?: number;
}
export interface MachineRunSummary {
  id: string;
  startedOn: string;
  startedAt: string;
  finished: boolean;
  seconds: number | null;
  results: MachineResults;
  confidence: PrepConfidence | null;
}
export interface MachineOverview {
  /** In the Practice lists: the week of the learner's plan that holds it, null when the plan leaves it out. */
  planWeek?: number | null;
  id: string;
  title: string;
  summary: string;
  minutes: number;
  task: PrepTask | null;
  runs: MachineRunSummary[];
}
export interface MachineStage {
  tests: string;
  features: Array<{ title: string; tests: string[] }>;
}
export interface MachineRun extends MachineRunSummary {
  buildId: string;
  title: string;
  minutes: number;
  code: string;
  answers: Record<string, string>;
  brief: string;
  helpers: string;
  checks: string[];
  /** Test name to the likely reason when a run never ends there. */
  hangNotes: Record<string, string>;
  must: MachineStage;
  hidden: MachineStage;
  /** The late change request, once the must-haves pass. */
  surprise: (MachineStage & { brief: string }) | null;
  /** Only once the build is finished. */
  review: Array<{ id: string; ask: string; look: string }> | null;
  sample: { code: string; notes: string } | null;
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
  /** In the Practice lists: the week of the learner's plan that holds it, null when the plan leaves it out. */
  planWeek?: number | null;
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
  saveMockAnswer: (runId: string, roundId: string, body: WrittenAnswer) =>
    fetchJson<{ saved: boolean }>(`/api/prep/mock-runs/${encodeURIComponent(runId)}/rounds/${encodeURIComponent(roundId)}/answer`, { method: "PUT", body: j(body) }),
  repairs: () => fetchJson<{ projects: RepairOverview[] }>("/api/prep/repair"),
  repair: (id: string) => fetchJson<RepairOverview>(`/api/prep/repair/${encodeURIComponent(id)}`),
  repairZip: (id: string) => fetchBlob(`/api/prep/repair/${encodeURIComponent(id)}/download`),
  startRepair: (id: string) => fetchJson<RepairRun>(`/api/prep/repair/${encodeURIComponent(id)}/runs`, { method: "POST" }),
  repairRun: (id: string) => fetchJson<RepairRun>(`/api/prep/repair-runs/${id}`),
  stopRepair: (id: string, seconds: number) =>
    fetchJson<RepairRun>(`/api/prep/repair-runs/${id}/stop`, { method: "POST", body: j({ seconds }) }),
  finishRepair: (id: string, body: { fixed: string[]; brokeOther: boolean; note: string }) =>
    fetchJson<RepairRun>(`/api/prep/repair-runs/${id}/finish`, { method: "POST", body: j(body) }),
  machines: () => fetchJson<{ builds: MachineOverview[] }>("/api/prep/machine"),
  machine: (id: string) => fetchJson<MachineOverview>(`/api/prep/machine/${encodeURIComponent(id)}`),
  startMachine: (id: string) => fetchJson<MachineRun>(`/api/prep/machine/${encodeURIComponent(id)}/runs`, { method: "POST" }),
  machineRun: (id: string) => fetchJson<MachineRun>(`/api/prep/machine-runs/${id}`),
  saveMachine: (id: string, body: { code?: string; answers?: Record<string, string> }) =>
    fetchJson<{ saved: boolean }>(`/api/prep/machine-runs/${id}`, { method: "PUT", body: j(body) }),
  machineResult: (id: string, body: { passed: Partial<Record<"must" | "hidden" | "surprise", number>>; code: string; seconds: number }) =>
    fetchJson<MachineRun>(`/api/prep/machine-runs/${id}/results`, { method: "POST", body: j(body) }),
  finishMachine: (id: string, seconds: number) =>
    fetchJson<MachineRun>(`/api/prep/machine-runs/${id}/finish`, { method: "POST", body: j({ seconds }) }),
  stories: () => fetchJson<StoryBank>("/api/prep/stories"),
  saveStory: (id: string, answers: Record<string, string>) =>
    fetchJson<{ saved: boolean }>(`/api/prep/stories/${encodeURIComponent(id)}`, { method: "PUT", body: j({ answers }) }),
  checks: () => fetchJson<{ checks: CheckOverview[] }>("/api/prep/checks"),
  check: (id: string) => fetchJson<CheckOverview>(`/api/prep/checks/${encodeURIComponent(id)}`),
  startCheck: (id: string) => fetchJson<CheckRun>(`/api/prep/checks/${encodeURIComponent(id)}/runs`, { method: "POST" }),
  checkRun: (id: string) => fetchJson<CheckRun>(`/api/prep/check-runs/${encodeURIComponent(id)}`),
  saveCheckAnswers: (runId: string, answers: Record<string, WrittenAnswer>) =>
    fetchJson<{ saved: boolean }>(`/api/prep/check-runs/${encodeURIComponent(runId)}/answers`, { method: "PUT", body: j({ answers }) }),
  saveCheckNote: (id: string, note: string) =>
    fetchJson<{ saved: boolean }>(`/api/prep/check-runs/${id}/note`, { method: "PUT", body: j({ note }) }),
  finishCheck: (runId: string, results: Record<string, PrepResult>, seconds: number) =>
    fetchJson<CheckRun>(`/api/prep/check-runs/${encodeURIComponent(runId)}/finish`, { method: "POST", body: j({ results, seconds }) }),
  scoreRound: (runId: string, roundId: string, body: RoundScores) =>
    fetchJson<MockRun>(`/api/prep/mock-runs/${encodeURIComponent(runId)}/rounds/${encodeURIComponent(roundId)}`, { method: "PUT", body: j(body) }),
  review: (token: string) => fetchJson<MockRun>(`/api/mock-review/${encodeURIComponent(token)}`),
  scoreAsReviewer: (token: string, roundId: string, body: RoundScores & { reviewer: string }) =>
    fetchJson<MockRun>(`/api/mock-review/${encodeURIComponent(token)}/rounds/${encodeURIComponent(roundId)}`, { method: "PUT", body: j(body) }),
  design: (id: string) =>
    fetchJson<PrepDesign & { task: PrepTask | null; writeups: WriteupSummary[]; baselines: Array<CheckRunSummary & { checkId: string }> }>(`/api/prep/designs/${encodeURIComponent(id)}`),
  submitWriteup: (id: string, answers: Partial<Record<WriteupPartId, string>>, seconds: number) =>
    fetchJson<Writeup>(`/api/prep/designs/${encodeURIComponent(id)}/writeups`, {
      method: "POST",
      body: JSON.stringify({ answers, seconds }),
    }),
  writeup: (id: string) => fetchJson<Writeup>(`/api/prep/writeups/${encodeURIComponent(id)}`),
  gradeWriteup: (id: string, ticks: string[]) =>
    fetchJson<Writeup>(`/api/prep/writeups/${encodeURIComponent(id)}/grade`, { method: "PUT", body: JSON.stringify({ ticks }) }),
  guides: () => fetchJson<{ guides: Array<Omit<PrepGuide, "body">> }>("/api/prep/guides"),
  mocks: () => fetchJson<{ mocks: MockSummary[] }>("/api/prep/mocks"),
  guide: (id: string) => fetchJson<PrepGuide | RetiredReading>(`/api/prep/guides/${encodeURIComponent(id)}`),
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
  savePlan: (body: Partial<PlanAnswers>) =>
    fetchJson<PrepPlan>("/api/prep/plan", { method: "PUT", body: JSON.stringify(body) }),
  previewPlan: (body: Partial<PlanAnswers> & { timelineWeeks: number }) =>
    fetchJson<PlanPreview>("/api/prep/plan/preview", { method: "POST", body: JSON.stringify(body) }),
  pause: () => fetchJson<PrepPlan>("/api/prep/plan/pause", { method: "POST" }),
  resume: () => fetchJson<PrepPlan>("/api/prep/plan/resume", { method: "POST" }),
  replan: () => fetchJson<{ plan: PrepPlan; movedWeeks: number; week: number }>("/api/prep/plan/replan", { method: "POST" }),
  today: (short = false) => fetchJson<PrepToday>(`/api/prep/today${short ? "?short=true" : ""}`),
  checkin: (choice: CheckinChoice | "dismiss") =>
    fetchJson<{ plan: PrepPlan; change: PrepPlanChange | null }>("/api/prep/plan/checkin", {
      method: "POST",
      body: JSON.stringify({ choice }),
    }),
  undoPlanChange: () => fetchJson<{ plan: PrepPlan }>("/api/prep/plan/undo", { method: "POST" }),
  week: (n?: number) => fetchJson<PrepWeek>(`/api/prep/week${n ? `?n=${n}` : ""}`),
  dsa: () => fetchJson<PrepDsa>("/api/prep/dsa"),
  course: () => fetchJson<PrepCourse>("/api/prep/course"),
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
