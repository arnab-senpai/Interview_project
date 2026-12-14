/**
 * Failure lab drill content, as the backend serves it from content/lab/<id>.yaml.
 * The simulation (sim.ts) reads the system part; the screen (LabView) reads the story part.
 */

export type StationKind = "client" | "edge" | "service" | "cache" | "db" | "control" | "storage";

export interface StationSpec {
  id: string;
  label: string;
  kind: StationKind;
  /** Workers (cores, threads, connections) that each serve one request at a time. */
  servers: number;
  /** Mean service time of one request, before multipliers. */
  serviceMs: number;
  /** Requests that wait for a worker; one more is turned away (an immediate error). */
  queueLimit: number;
  /** Skip work for requests whose caller already gave up. Off by default, as in most real servers. */
  dropExpired?: boolean;
  cpuMultiplier?: number;
  /** Fixed extra time on every request (a slow network hop). */
  extraMs?: number;
  /** Where the box sits on the diagram: [column, row]. */
  at: [number, number];
}

export interface CacheSpec {
  id: string;
  label: string;
  keys: number;
  /** Reads from the source return a value the client rejects (a bad config value). */
  badSource?: boolean;
  /** A failed or timed-out source read deletes the key (the automated "fix"). */
  deleteOnError?: boolean;
  at: [number, number];
}

export interface MemberGroupSpec {
  id: string;
  label: string;
  count: number;
  /** Each member renews its lease this often through the station below. */
  renewEverySec: number;
  station: string;
  timeoutMs: number;
  /** A member that failed to renew is out of service and tries again after this long. */
  retryMs: number;
  /** Service time multiplier for each renewal (membership lists grow). */
  sizeFactor?: number;
  at: [number, number];
}

export type Step = { station: string } | { members: string } | { cache: string; miss: Step[] };

export interface FlowSpec {
  id: string;
  label: string;
  /** Logical requests per second (each simulated request stands for many real ones). */
  rate: number;
  timeoutMs: number;
  retries: number;
  backoffMs: number;
  path: Step[];
  /** Fraction of arriving requests let in; the rest are turned away at the door. */
  admit?: number;
  at: [number, number];
}

export interface Effect {
  /** "station.<id>.<param>", "flow.<id>.<param>", "cache.<id>.<param>", "members.<id>.<param>". */
  set: string;
  to: number | boolean;
  /** Ramp a number to its new value over this many seconds instead of jumping. */
  overSec?: number;
}

export interface Condition {
  metric: string;
  below?: number;
  atLeast?: number;
  equals?: number | boolean;
}

export interface ActionSpec {
  id: string;
  label: string;
  detail: string;
  /** Seconds between pressing it and the change landing. */
  takesSec: number;
  effects: Effect[];
  requires?: Condition[];
  failText?: string;
  /** Log line when the change lands. */
  log?: string;
  /** Can be used more than once (toggles, scale steps). */
  repeatable?: boolean;
  group?: string;
}

export interface ChartSpec {
  metric: string;
  label: string;
  unit: "%" | "ms" | "rps" | "n";
  /** A line drawn across the chart, such as the SLO target. */
  target?: number;
}

export interface LinkSpec {
  from: string;
  to: string;
  label?: string;
}

export interface ChoiceOption {
  text: string;
  correct?: boolean;
  why: string;
}

export interface DrillSource {
  title: string;
  publisher: string;
  date: string;
  url: string;
}

export interface Drill {
  id: string;
  title: string;
  summary: string;
  difficulty: "warm-up" | "core" | "hard";
  minutes: number;
  concepts: string[];
  seed: number;
  /** Wall clock of simulated second 0, "HH:MM". */
  clockStart: string;
  /** Simulated seconds the drill may run before it ends unresolved. */
  maxSec: number;
  page: { title: string; body: string };
  scaleNote?: string;
  system: {
    stations: StationSpec[];
    caches: CacheSpec[];
    members: MemberGroupSpec[];
    flows: FlowSpec[];
    links: LinkSpec[];
  };
  slo: { flow: string; successAtLeast: number; p99Below: number };
  /** The incident is over once the SLO holds this long with these conditions true. */
  resolve: { holdSec: number; require: Condition[]; requireText: string };
  faults: Array<{ at: number; effects: Effect[] }>;
  logs: Array<{ at: number; text: string; level?: "info" | "warn" | "error" }>;
  changes: Array<{ at: number; who: string; text: string }>;
  charts: ChartSpec[];
  actions: ActionSpec[];
  hints: string[];
  diagnose: { question: string; options: ChoiceOption[] };
  prevent: { question: string; options: Array<{ text: string; good: boolean; why: string }> };
  debrief: { whatHappened: string; timeline: Array<{ when: string; text: string }>; lessons: string[] };
  source: DrillSource;
  /** Content checks: action plans that must or must not resolve the incident. */
  checks?: Array<{ name: string; plan: Array<{ at: number; action: string }>; resolves: boolean }>;
}

export interface DrillListItem {
  id: string;
  title: string;
  summary: string;
  difficulty: Drill["difficulty"];
  minutes: number;
  concepts: string[];
  source: DrillSource;
  runs: number;
  solved: boolean;
  bestSec: number | null;
}

export interface LabRunIn {
  resolved: boolean;
  /** Simulated seconds from the page to the end of the incident (or to giving up). */
  simSec: number;
  actions: Array<{ id: string; at: number; ok: boolean }>;
  diagnosisCorrect: boolean;
  diagnosisTries: number;
  hintsUsed: number;
}
