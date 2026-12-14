/**
 * The Failure lab's discrete-event simulation.
 *
 * Requests arrive at random (Poisson), wait in queues, hold a worker for a random time, time out at
 * the caller, and retry. Nothing is scripted past the fault itself: overload, retry storms and
 * feedback loops come out of those rules, so a fix works in the lab only if it would work for the
 * same reason in the real system. Pure TypeScript with no DOM, so the content check runs it in Node.
 *
 * Time is in milliseconds inside the engine and in seconds at the edges (drill content, samples).
 */
import type { ActionSpec, Condition, Drill, Effect, Step } from "./types";

type Op =
  | { op: "st"; id: string }
  | { op: "mem"; id: string }
  | { op: "get"; id: string; skip: number }
  | { op: "fill"; id: string };

interface Logical {
  flow: FlowState;
  start: number;
  attempts: number;
  finished: boolean;
}

interface Req {
  logical: Logical | null;
  ops: Op[];
  pc: number;
  done: boolean;
  key: number;
  cacheId: string | null;
  size: number;
  onOk?: () => void;
  onFail?: () => void;
}

interface StationState {
  id: string;
  label: string;
  servers: number;
  serviceMs: number;
  queueLimit: number;
  dropExpired: boolean;
  cpuMultiplier: number;
  extraMs: number;
  busy: number;
  queue: Fifo<Req>;
  busyArea: number;
  lastChange: number;
  rejected: number;
  served: number;
}

interface CacheState {
  id: string;
  label: string;
  keys: number;
  badSource: boolean;
  deleteOnError: boolean;
  valid: Uint8Array;
  validCount: number;
  gets: number;
  hits: number;
}

interface MemberState {
  id: string;
  label: string;
  count: number;
  renewEverySec: number;
  station: string;
  timeoutMs: number;
  retryMs: number;
  sizeFactor: number;
  /** Fraction of members allowed to send renewals (0 = paused). */
  allow: number;
  inService: Uint8Array;
  inCount: number;
}

interface FlowState {
  id: string;
  label: string;
  rate: number;
  timeoutMs: number;
  retries: number;
  backoffMs: number;
  admit: number;
  ops: Op[];
  arrivals: number;
  attempts: number;
  ok: number;
  failed: number;
  shed: number;
  latencies: number[];
}

export interface Sample {
  t: number;
  v: Record<string, number>;
}

export interface LogLine {
  t: number;
  text: string;
  level: "info" | "warn" | "error";
}

export interface ActionResult {
  ok: boolean;
  text: string;
}

class Fifo<T> {
  private items: T[] = [];
  private head = 0;
  get length() {
    return this.items.length - this.head;
  }
  push(x: T) {
    this.items.push(x);
  }
  shift(): T | undefined {
    if (this.head >= this.items.length) return undefined;
    const x = this.items[this.head++];
    if (this.head > 1024 && this.head * 2 > this.items.length) {
      this.items = this.items.slice(this.head);
      this.head = 0;
    }
    return x;
  }
  clear() {
    this.items = [];
    this.head = 0;
  }
}

interface Ev {
  t: number;
  seq: number;
  fn: () => void;
}

class Heap {
  private a: Ev[] = [];
  get size() {
    return this.a.length;
  }
  peek(): Ev | undefined {
    return this.a[0];
  }
  push(e: Ev) {
    const a = this.a;
    a.push(e);
    let i = a.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (less(a[p], a[i])) break;
      [a[p], a[i]] = [a[i], a[p]];
      i = p;
    }
  }
  pop(): Ev | undefined {
    const a = this.a;
    if (a.length === 0) return undefined;
    const top = a[0];
    const last = a.pop()!;
    if (a.length > 0) {
      a[0] = last;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        const r = l + 1;
        let m = i;
        if (l < a.length && less(a[l], a[m])) m = l;
        if (r < a.length && less(a[r], a[m])) m = r;
        if (m === i) break;
        [a[m], a[i]] = [a[i], a[m]];
        i = m;
      }
    }
    return top;
  }
}

const less = (x: Ev, y: Ev) => x.t < y.t || (x.t === y.t && x.seq < y.seq);

function mulberry32(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function compile(steps: Step[], out: Op[] = []): Op[] {
  for (const s of steps) {
    if ("station" in s) out.push({ op: "st", id: s.station });
    else if ("members" in s) out.push({ op: "mem", id: s.members });
    else {
      const get: Op = { op: "get", id: s.cache, skip: -1 };
      out.push(get);
      compile(s.miss, out);
      out.push({ op: "fill", id: s.cache });
      get.skip = out.length;
    }
  }
  return out;
}

function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return NaN;
  const i = Math.min(sorted.length - 1, Math.floor(p * sorted.length));
  return sorted[i];
}

/** A running system for one drill. */
export class Sim {
  readonly drill: Drill;
  /** Simulated time in milliseconds. */
  t = 0;
  samples: Sample[] = [];
  logs: LogLine[] = [];
  alertAt: number | null = null;
  resolvedAt: number | null = null;
  /** Actions pressed, with their landing time; failed ones are kept with ok=false. */
  history: Array<{ id: string; at: number; ok: boolean; landsAt: number }> = [];

  private heap = new Heap();
  private seq = 0;
  private rng: () => number;
  private stations = new Map<string, StationState>();
  private caches = new Map<string, CacheState>();
  private members = new Map<string, MemberState>();
  private flows = new Map<string, FlowState>();
  private ramps: Array<{ path: string; from: number; to: number; t0: number; t1: number }> = [];
  private badFor = 0;
  private goodFor = 0;
  private flags = new Set<string>();

  constructor(drill: Drill) {
    this.drill = drill;
    this.rng = mulberry32(drill.seed);
    const sys = drill.system;
    for (const s of sys.stations) {
      this.stations.set(s.id, {
        id: s.id, label: s.label, servers: s.servers, serviceMs: s.serviceMs, queueLimit: s.queueLimit,
        dropExpired: Boolean(s.dropExpired), cpuMultiplier: s.cpuMultiplier ?? 1, extraMs: s.extraMs ?? 0,
        busy: 0, queue: new Fifo<Req>(), busyArea: 0, lastChange: 0, rejected: 0, served: 0,
      });
    }
    for (const c of sys.caches) {
      const valid = new Uint8Array(c.keys).fill(1);
      this.caches.set(c.id, {
        id: c.id, label: c.label, keys: c.keys, badSource: Boolean(c.badSource), deleteOnError: Boolean(c.deleteOnError),
        valid, validCount: c.keys, gets: 0, hits: 0,
      });
    }
    for (const m of sys.members) {
      const st: MemberState = {
        id: m.id, label: m.label, count: m.count, renewEverySec: m.renewEverySec, station: m.station,
        timeoutMs: m.timeoutMs, retryMs: m.retryMs, sizeFactor: m.sizeFactor ?? 1, allow: 1,
        inService: new Uint8Array(m.count).fill(1), inCount: m.count,
      };
      this.members.set(m.id, st);
      for (let i = 0; i < m.count; i++) this.at(this.rng() * m.renewEverySec * 1000, () => this.renew(st, i));
    }
    for (const f of sys.flows) {
      const st: FlowState = {
        id: f.id, label: f.label, rate: f.rate, timeoutMs: f.timeoutMs, retries: f.retries, backoffMs: f.backoffMs,
        admit: f.admit ?? 1, ops: compile(f.path), arrivals: 0, attempts: 0, ok: 0, failed: 0, shed: 0, latencies: [],
      };
      this.flows.set(f.id, st);
      this.at(this.expo(1000 / Math.max(f.rate, 0.001)), () => this.arrive(st));
    }
    for (const f of drill.faults) this.at(f.at * 1000, () => this.applyEffects(f.effects));
    for (const l of drill.logs) this.at(l.at * 1000, () => this.log(l.text, l.level ?? "info"));
    this.at(1000, () => this.second());
    this.at(250, () => this.rampTick());
  }

  // --- public --------------------------------------------------------------------------------

  get sec() {
    return this.t / 1000;
  }

  /** Run until simulated second `sec`. */
  runUntil(sec: number) {
    const end = sec * 1000;
    for (;;) {
      const e = this.heap.peek();
      if (!e || e.t > end) break;
      this.heap.pop();
      this.t = e.t;
      e.fn();
    }
    this.t = end;
  }

  /** The latest per-second sample. */
  get last(): Record<string, number> {
    return this.samples.length ? this.samples[this.samples.length - 1].v : {};
  }

  /** A parameter's current value, or a metric averaged over the last five seconds. */
  value(path: string): number | boolean {
    const p = this.param(path);
    if (p !== undefined) return p;
    const recent = this.samples.slice(-5).map((s) => s.v[path]).filter((x) => Number.isFinite(x));
    return recent.length ? recent.reduce((a, b) => a + b, 0) / recent.length : NaN;
  }

  check(c: Condition): boolean {
    const v = this.value(c.metric);
    if (c.equals !== undefined) return v === c.equals || (typeof v === "number" && Math.abs(v - Number(c.equals)) < 1e-9);
    if (typeof v !== "number" || Number.isNaN(v)) return false;
    if (c.below !== undefined && !(v < c.below)) return false;
    if (c.atLeast !== undefined && !(v >= c.atLeast)) return false;
    return true;
  }

  /** Whether the action can be pressed now: once-only actions are spent after a successful press. */
  available(a: ActionSpec): boolean {
    if (this.resolvedAt !== null) return false;
    if (a.repeatable) return !this.history.some((h) => h.id === a.id && h.ok && h.landsAt > this.t);
    return !this.history.some((h) => h.id === a.id && h.ok);
  }

  /** Press an action. A failed precondition costs the time it took to find out, and changes nothing. */
  act(id: string): ActionResult {
    const a = this.drill.actions.find((x) => x.id === id);
    if (!a) return { ok: false, text: "Unknown action" };
    if (!this.available(a)) return { ok: false, text: "Already done" };
    const blocked = (a.requires ?? []).some((c) => !this.check(c));
    if (blocked) {
      this.history.push({ id, at: this.t, ok: false, landsAt: this.t });
      const text = a.failText ?? `${a.label}: failed`;
      this.log(text, "error");
      return { ok: false, text };
    }
    const landsAt = this.t + a.takesSec * 1000;
    this.history.push({ id, at: this.t, ok: true, landsAt });
    this.log(`You: ${a.label}${a.takesSec > 0 ? ` (lands in ${fmtDur(a.takesSec)})` : ""}`, "info");
    this.at(landsAt, () => {
      this.applyEffects(a.effects);
      if (a.log) this.log(a.log, "info");
    });
    return { ok: true, text: a.takesSec > 0 ? `Lands in ${fmtDur(a.takesSec)}` : "Done" };
  }

  /** Actions pressed whose change has not landed yet. */
  pending(): Array<{ id: string; landsAt: number }> {
    return this.history.filter((h) => h.ok && h.landsAt > this.t).map((h) => ({ id: h.id, landsAt: h.landsAt }));
  }

  // --- engine --------------------------------------------------------------------------------

  private at(t: number, fn: () => void) {
    this.heap.push({ t: Math.max(t, this.t), seq: this.seq++, fn });
  }

  private expo(mean: number) {
    return -Math.log(1 - this.rng()) * mean;
  }

  private log(text: string, level: LogLine["level"]) {
    this.logs.push({ t: this.t / 1000, text, level });
  }

  private arrive(f: FlowState) {
    this.at(this.t + this.expo(1000 / Math.max(f.rate, 0.001)), () => this.arrive(f));
    if (f.rate <= 0.001) return;
    f.arrivals++;
    const logical: Logical = { flow: f, start: this.t, attempts: 0, finished: false };
    if (this.rng() >= f.admit) {
      f.shed++;
      this.finish(logical, false);
      return;
    }
    this.attempt(logical);
  }

  private attempt(logical: Logical) {
    const f = logical.flow;
    logical.attempts++;
    f.attempts++;
    const req: Req = { logical, ops: f.ops, pc: 0, done: false, key: -1, cacheId: null, size: 1 };
    this.at(this.t + f.timeoutMs, () => this.fail(req));
    this.step(req);
  }

  private finish(logical: Logical, ok: boolean) {
    if (logical.finished) return;
    logical.finished = true;
    const f = logical.flow;
    if (ok) {
      f.ok++;
      f.latencies.push(this.t - logical.start);
    } else f.failed++;
  }

  private ok(req: Req) {
    if (req.done) return;
    req.done = true;
    if (req.onOk) return req.onOk();
    if (req.logical) this.finish(req.logical, true);
  }

  private fail(req: Req) {
    if (req.done) return;
    req.done = true;
    if (req.cacheId !== null && req.key >= 0) {
      const c = this.caches.get(req.cacheId)!;
      if (c.deleteOnError) this.setKey(c, req.key, 0);
    }
    if (req.onFail) return req.onFail();
    const logical = req.logical;
    if (!logical) return;
    const f = logical.flow;
    if (logical.attempts <= f.retries) {
      const wait = f.backoffMs * Math.pow(2, logical.attempts - 1) * (0.5 + this.rng());
      this.at(this.t + wait, () => this.attempt(logical));
    } else this.finish(logical, false);
  }

  private setKey(c: CacheState, k: number, v: 0 | 1) {
    if (c.valid[k] === v) return;
    c.valid[k] = v;
    c.validCount += v ? 1 : -1;
  }

  /** Walk a request through its path until it has to wait at a station. */
  private step(req: Req) {
    while (!req.done) {
      if (req.pc >= req.ops.length) return this.ok(req);
      const op = req.ops[req.pc];
      if (op.op === "st") {
        this.enter(this.stations.get(op.id)!, req);
        return;
      }
      if (op.op === "mem") {
        const m = this.members.get(op.id)!;
        const i = Math.floor(this.rng() * m.count);
        if (!m.inService[i]) return this.fail(req);
        req.pc++;
      } else if (op.op === "get") {
        const c = this.caches.get(op.id)!;
        const k = Math.floor(this.rng() * c.keys);
        c.gets++;
        if (c.valid[k]) {
          c.hits++;
          req.pc = op.skip;
        } else {
          req.key = k;
          req.cacheId = c.id;
          req.pc++;
        }
      } else {
        const c = this.caches.get(op.id)!;
        if (c.badSource) return this.fail(req);
        this.setKey(c, req.key, 1);
        req.cacheId = null;
        req.pc++;
      }
    }
  }

  private account(s: StationState) {
    s.busyArea += Math.min(s.busy, s.servers) * (this.t - s.lastChange);
    s.lastChange = this.t;
  }

  private enter(s: StationState, req: Req) {
    if (s.busy < s.servers) this.serve(s, req);
    else if (s.queue.length < s.queueLimit) s.queue.push(req);
    else {
      s.rejected++;
      this.fail(req);
    }
  }

  private serve(s: StationState, req: Req) {
    this.account(s);
    s.busy++;
    const dur = this.expo(s.serviceMs * s.cpuMultiplier * req.size) + s.extraMs;
    this.at(this.t + dur, () => {
      this.account(s);
      s.busy--;
      s.served++;
      if (!req.done) {
        req.pc++;
        this.step(req);
      }
      this.pump(s);
    });
  }

  private pump(s: StationState) {
    while (s.busy < s.servers && s.queue.length > 0) {
      const next = s.queue.shift()!;
      if (s.dropExpired && next.done) continue;
      this.serve(s, next);
    }
  }

  private renew(m: MemberState, i: number) {
    const slot = Math.floor(m.allow * m.count + 1e-9);
    if (i >= slot) {
      this.at(this.t + 1000, () => this.renew(m, i));
      return;
    }
    const req: Req = {
      logical: null, ops: [{ op: "st", id: m.station }], pc: 0, done: false, key: -1, cacheId: null, size: m.sizeFactor,
      onOk: () => {
        if (!m.inService[i]) {
          m.inService[i] = 1;
          m.inCount++;
        }
        this.at(this.t + m.renewEverySec * 1000 * (0.9 + 0.2 * this.rng()), () => this.renew(m, i));
      },
      onFail: () => {
        if (m.inService[i]) {
          m.inService[i] = 0;
          m.inCount--;
        }
        this.at(this.t + m.retryMs * (0.5 + this.rng()), () => this.renew(m, i));
      },
    };
    this.at(this.t + m.timeoutMs, () => this.fail(req));
    this.step(req);
  }

  private param(path: string): number | boolean | undefined {
    const [kind, id, key] = path.split(".");
    const obj: Record<string, unknown> | undefined =
      kind === "station" ? (this.stations.get(id) as never) : kind === "flow" ? (this.flows.get(id) as never)
        : kind === "cache" ? (this.caches.get(id) as never) : kind === "members" ? (this.members.get(id) as never) : undefined;
    if (!obj || !(key in obj)) return undefined;
    const v = obj[key];
    return typeof v === "number" || typeof v === "boolean" ? v : undefined;
  }

  private setParam(path: string, to: number | boolean) {
    const [kind, id, key] = path.split(".");
    if (kind === "cache" && key === "flush") {
      const c = this.caches.get(id)!;
      c.valid.fill(0);
      c.validCount = 0;
      return;
    }
    if (kind === "members" && key === "restart") {
      const m = this.members.get(id)!;
      m.inService.fill(0);
      m.inCount = 0;
      return;
    }
    const obj = (kind === "station" ? this.stations.get(id) : kind === "flow" ? this.flows.get(id)
      : kind === "cache" ? this.caches.get(id) : this.members.get(id)) as unknown as Record<string, unknown>;
    if (kind === "station") this.account(obj as unknown as StationState);
    obj[key] = to;
    if (kind === "station" && key === "servers") this.pump(obj as unknown as StationState);
    if (kind === "station" && key === "queueLimit") {
      const s = obj as unknown as StationState;
      while (s.queue.length > s.queueLimit) {
        const r = s.queue.shift()!;
        s.rejected++;
        this.fail(r);
      }
    }
  }

  private applyEffects(effects: Effect[]) {
    for (const e of effects) {
      this.ramps = this.ramps.filter((r) => r.path !== e.set);
      if (e.overSec && typeof e.to === "number") {
        const from = Number(this.param(e.set) ?? 0);
        this.ramps.push({ path: e.set, from, to: e.to, t0: this.t, t1: this.t + e.overSec * 1000 });
      } else this.setParam(e.set, e.to);
    }
  }

  private rampTick() {
    this.at(this.t + 250, () => this.rampTick());
    if (!this.ramps.length) return;
    for (const r of this.ramps) {
      const x = Math.min(1, (this.t - r.t0) / (r.t1 - r.t0));
      let v = r.from + (r.to - r.from) * x;
      if (r.path.endsWith(".servers")) v = Math.round(v);
      this.setParam(r.path, v);
    }
    this.ramps = this.ramps.filter((r) => this.t < r.t1);
  }

  /** Close one simulated second: record metrics, raise log lines, check the alert and the SLO. */
  private second() {
    this.at(this.t + 1000, () => this.second());
    const v: Record<string, number> = {};
    for (const f of this.flows.values()) {
      const finished = f.ok + f.failed;
      const lat = f.latencies.sort((a, b) => a - b);
      v[`flow.${f.id}.rps`] = f.arrivals;
      v[`flow.${f.id}.attempts`] = f.attempts;
      v[`flow.${f.id}.success`] = finished ? (100 * f.ok) / finished : f.arrivals ? NaN : 100;
      v[`flow.${f.id}.p50`] = percentile(lat, 0.5);
      v[`flow.${f.id}.p99`] = percentile(lat, 0.99);
      v[`flow.${f.id}.shed`] = f.shed;
      v[`flow.${f.id}.admit`] = f.admit * 100;
      f.arrivals = f.attempts = f.ok = f.failed = f.shed = 0;
      f.latencies = [];
    }
    for (const s of this.stations.values()) {
      this.account(s);
      v[`station.${s.id}.util`] = Math.min(100, (100 * s.busyArea) / (Math.max(s.servers, 1) * 1000));
      v[`station.${s.id}.queue`] = s.queue.length;
      v[`station.${s.id}.rejected`] = s.rejected;
      v[`station.${s.id}.served`] = s.served;
      v[`station.${s.id}.servers`] = s.servers;
      s.busyArea = 0;
      s.rejected = 0;
      s.served = 0;
    }
    for (const c of this.caches.values()) {
      v[`cache.${c.id}.hit`] = c.gets ? (100 * c.hits) / c.gets : 100;
      v[`cache.${c.id}.valid`] = (100 * c.validCount) / c.keys;
      c.gets = c.hits = 0;
    }
    for (const m of this.members.values()) v[`members.${m.id}.in`] = (100 * m.inCount) / m.count;
    // A second with nothing finished keeps the last success rate, so charts don't flicker.
    const prev = this.last;
    for (const k of Object.keys(v)) if (Number.isNaN(v[k]) && k.endsWith(".success")) v[k] = prev[k] ?? 100;
    this.samples.push({ t: this.t / 1000, v });
    this.autoLogs(v);
    this.watch(v);
  }

  private flag(key: string, on: boolean): boolean {
    const had = this.flags.has(key);
    if (on && !had) this.flags.add(key);
    if (!on && had) this.flags.delete(key);
    return on !== had;
  }

  private autoLogs(v: Record<string, number>) {
    for (const s of this.stations.values()) {
      const util = v[`station.${s.id}.util`];
      const q = v[`station.${s.id}.queue`];
      const rej = v[`station.${s.id}.rejected`];
      if (util >= 97 && q > 0 && this.flag(`busy:${s.id}`, true)) this.log(`${s.label}: all ${s.servers} workers busy, ${Math.round(q)} waiting`, "warn");
      else if (util < 75 && this.flag(`busy:${s.id}`, false)) this.log(`${s.label}: back under 75% busy`, "info");
      if (rej > 0 && this.flag(`rej:${s.id}`, true)) this.log(`${s.label}: queue full, turning requests away (${Math.round(rej)}/s)`, "error");
      else if (rej === 0 && this.flag(`rej:${s.id}`, false)) this.log(`${s.label}: no longer turning requests away`, "info");
    }
    for (const c of this.caches.values()) {
      const hit = v[`cache.${c.id}.hit`];
      if (hit < 50 && this.flag(`hit:${c.id}`, true)) this.log(`${c.label}: hit rate down to ${Math.round(hit)}%`, "warn");
      else if (hit > 90 && this.flag(`hit:${c.id}`, false)) this.log(`${c.label}: hit rate back to ${Math.round(hit)}%`, "info");
    }
    for (const m of this.members.values()) {
      const inPct = v[`members.${m.id}.in`];
      if (inPct < 95 && this.flag(`mem:${m.id}`, true)) this.log(`${m.label}: ${m.count - m.inCount} of ${m.count} out of service (lease renewal failed)`, "error");
      else if (inPct >= 99 && this.flag(`mem:${m.id}`, false)) this.log(`${m.label}: all back in service`, "info");
    }
  }

  private watch(v: Record<string, number>) {
    const { slo, resolve } = this.drill;
    const success = v[`flow.${slo.flow}.success`];
    const p99 = v[`flow.${slo.flow}.p99`];
    const good = success >= slo.successAtLeast * 100 && (Number.isNaN(p99) || p99 < slo.p99Below);
    this.badFor = good ? 0 : this.badFor + 1;
    if (this.alertAt === null && this.badFor >= 10) {
      this.alertAt = this.t / 1000;
      this.log(`PAGE: ${this.drill.page.title}`, "error");
    }
    if (this.alertAt === null || this.resolvedAt !== null) return;
    const required = resolve.require.every((c) => this.check(c));
    this.goodFor = good && required ? this.goodFor + 1 : 0;
    if (this.goodFor >= resolve.holdSec) {
      this.resolvedAt = this.t / 1000;
      this.log(`Resolved: the SLO held for ${resolve.holdSec}s`, "info");
    }
  }

  /** Seconds the SLO has held (with the resolve conditions) so far, for the progress bar. */
  get holding() {
    return this.goodFor;
  }
}

export function fmtDur(sec: number): string {
  if (sec < 60) return `${Math.round(sec)}s`;
  const m = Math.floor(sec / 60);
  const s = Math.round(sec % 60);
  return s ? `${m}m ${s}s` : `${m} min`;
}

/** Wall clock for a simulated second, from the drill's "HH:MM" start. */
export function clock(start: string, sec: number): string {
  const [h, m] = start.split(":").map(Number);
  const total = h * 3600 + m * 60 + Math.floor(sec);
  const hh = Math.floor(total / 3600) % 24;
  const mm = Math.floor((total % 3600) / 60);
  const ss = total % 60;
  return `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
}

/** Run a drill headless with a plan of actions; used by the content check and tests. */
export function simulatePlan(drill: Drill, plan: Array<{ at: number; action: string }>, maxSec = drill.maxSec) {
  const sim = new Sim(drill);
  const queue = [...plan].sort((a, b) => a.at - b.at);
  // Plan times count from the page, as a learner would act.
  let base: number | null = null;
  for (let s = 1; s <= maxSec; s++) {
    sim.runUntil(s);
    if (sim.alertAt !== null && base === null) base = sim.alertAt;
    while (base !== null && queue.length && queue[0].at + base <= s) {
      const step = queue.shift()!;
      sim.act(step.action);
    }
    if (sim.resolvedAt !== null) break;
  }
  return sim;
}
