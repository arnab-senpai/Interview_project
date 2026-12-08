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
  problems?: PrepProblem[];
  tasks?: Array<PrepTask & { why: string | null }>;
}

export interface PrepToday {
  date: string;
  week: number;
  minutes: number;
  plan: PrepPlan;
  readiness: Readiness;
  state: "not_started" | "active" | "finished";
  startsOn?: string;
  isBuffer: boolean;
  cards: PrepCard[];
  minutesLeft?: number;
  weekProgress?: { dsaDone: number; dsaTarget: number; tasksDone: number; tasksTotal: number };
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
}

export interface MistakeTag {
  id: string;
  label: string;
}

export interface PrepDsa {
  patterns: Array<{ id: string; title: string; week: number; signal: string; problems: PrepProblem[] }>;
  mistakeTags: MistakeTag[];
  mistakes: Array<MistakeTag & { count: number }>;
}

export interface AttemptLogged {
  problemId: string;
  kind: "new" | "resolve";
  result: PrepResult;
  nextDueOn: string | null;
  retired: boolean;
}

export interface PrepGuide {
  id: string;
  title: string;
  track: "dsa" | "lld" | "hld";
  kind: "primer" | "chapter" | "problem" | "template";
  minutes: number;
  summary: string;
  language: "python" | "java";
  javaReason: string | null;
  patternId: string | null;
  sources: Array<{ title: string; url: string | null }>;
  lastVerified: string;
  body: string;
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

export const prepApi = {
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
  guide: (id: string) => fetchJson<PrepGuide>(`/api/prep/guides/${encodeURIComponent(id)}`),
  plan: () => fetchJson<PrepPlanResponse>("/api/prep/plan"),
  savePlan: (body: Partial<Pick<PrepPlan, "startDate" | "hoursPerWeek" | "level" | "language">>) =>
    fetchJson<PrepPlan>("/api/prep/plan", { method: "PUT", body: JSON.stringify(body) }),
  today: () => fetchJson<PrepToday>("/api/prep/today"),
  week: (n?: number) => fetchJson<PrepWeek>(`/api/prep/week${n ? `?n=${n}` : ""}`),
  dsa: () => fetchJson<PrepDsa>("/api/prep/dsa"),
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
