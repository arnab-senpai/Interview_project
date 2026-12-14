import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AlertTriangle, ArrowLeft, BellRing, CheckCircle2, ExternalLink, FastForward, Flag, Lightbulb, Pause, Play, RotateCcw, Siren, XCircle } from "lucide-react";
import { labApi, type LabSummary } from "../../api/lab";
import { Sim, clock, fmtDur } from "../../lab/sim";
import type { ActionSpec, Drill, DrillListItem } from "../../lab/types";
import { LabChart } from "./LabChart";
import { LabDiagram } from "./LabDiagram";

interface Props {
  drillId?: string;
  onOpen: (id: string | null) => void;
}

/** Library → Failure lab: incident drills rebuilt from public postmortems. */
export const LabView: React.FC<Props> = ({ drillId, onOpen }) => {
  if (drillId) return <DrillScreen key={drillId} drillId={drillId} onBack={() => onOpen(null)} />;
  return <DrillList onOpen={onOpen} />;
};

const DIFFICULTY: Record<Drill["difficulty"], string> = { "warm-up": "Warm-up", core: "Core", hard: "Hard" };

const DrillList: React.FC<{ onOpen: (id: string) => void }> = ({ onOpen }) => {
  const [drills, setDrills] = useState<DrillListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    labApi.drills().then((r) => setDrills(r.drills), (e) => setError(String(e?.message ?? e)));
  }, []);
  return (
    <div className="library-body lab-list">
      <p className="library-intro">
        Real outages, rebuilt as small systems you can operate. You get paged, read the dashboards, logs and recent changes,
        then act. The system is simulated request by request, so a fix works here only if it would work for the same reason
        in production. Each drill ends with what actually happened, from the company's own postmortem.
      </p>
      {error && <div className="library-empty">Couldn't load the drills: {error}</div>}
      <div className="library-grid lab-grid">
        {(drills ?? []).map((d) => (
          <button key={d.id} className="library-card lab-card" onClick={() => onOpen(d.id)}>
            <span className="lab-card-top">
              <span className="lab-diff" data-level={d.difficulty}>{DIFFICULTY[d.difficulty]}</span>
              {d.solved ? (
                <span className="lab-solved"><CheckCircle2 size={12} /> Resolved in {fmtDur(d.bestSec ?? 0)}</span>
              ) : d.runs ? (
                <span className="lab-tried">{d.runs} {d.runs === 1 ? "try" : "tries"}</span>
              ) : null}
            </span>
            <span className="library-card-title">{d.title}</span>
            <span className="library-card-sig">{d.summary}</span>
            <span className="lab-concepts">{d.concepts.map((c) => <span key={c}>{c}</span>)}</span>
            <span className="library-card-meta">
              About {d.minutes} min · Based on {d.source.publisher}, {d.source.date.slice(0, 4)}
            </span>
          </button>
        ))}
        {!drills && !error && <div className="library-empty">Loading drills…</div>}
      </div>
    </div>
  );
};

type Phase = "brief" | "run" | "diagnose" | "prevent" | "debrief";
type EndReason = "resolved" | "gave-up" | "timeout";
const SPEEDS = [1, 4, 16] as const;
const TICK_MS = 200;

function relBefore(sec: number): string {
  const s = Math.abs(sec);
  const word = sec >= 0 ? "before the page" : "after the page";
  if (s < 90) return `${Math.round(s)}s ${word}`;
  if (s < 5400) return `${Math.round(s / 60)} min ${word}`;
  if (s < 172800) return `${Math.round(s / 3600)} h ${word}`;
  return `${Math.round(s / 86400)} days ${word}`;
}

const DrillScreen: React.FC<{ drillId: string; onBack: () => void }> = ({ drillId, onBack }) => {
  const [drill, setDrill] = useState<Drill | null>(null);
  const [summary, setSummary] = useState<LabSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [phase, setPhase] = useState<Phase>("brief");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    labApi.drill(drillId).then((r) => {
      setDrill(r.drill);
      setSummary({ runs: r.runs.length, solved: r.solved, bestSec: r.bestSec });
    }, (e) => setError(String(e?.message ?? e)));
  }, [drillId]);

  if (error) return <div className="library-body"><button className="link-btn" onClick={onBack}><ArrowLeft size={13} /> All drills</button><p className="library-empty">Couldn't load this drill: {error}</p></div>;
  if (!drill) return <div className="library-body"><p className="library-empty">Loading…</p></div>;
  if (phase === "brief") return <Briefing drill={drill} summary={summary} onBack={onBack} onStart={() => setPhase("run")} />;
  return (
    <IncidentRun
      key={attempt}
      drill={drill}
      onBack={onBack}
      onAgain={() => {
        setAttempt((a) => a + 1);
        setPhase("run");
      }}
      onSaved={setSummary}
    />
  );
};

const Briefing: React.FC<{ drill: Drill; summary: LabSummary | null; onBack: () => void; onStart: () => void }> = ({ drill, summary, onBack, onStart }) => (
  <div className="library-body lab-brief">
    <button className="link-btn lab-back" onClick={onBack}><ArrowLeft size={13} /> All drills</button>
    <div className="lab-brief-grid">
      <section>
        <span className="lab-diff" data-level={drill.difficulty}>{DIFFICULTY[drill.difficulty]}</span>
        <h1 className="lab-title">{drill.title}</h1>
        <p className="lab-lede">{drill.page.body}</p>
        <ul className="lab-rules">
          <li>The system runs on its own. You'll start at the moment you're paged, with the minutes before it on the charts.</li>
          <li>Every action takes time to land, like in real life. Some help, some do nothing, and some make it worse.</li>
          <li>The incident is over when: {drill.resolve.requireText}</li>
          <li>Name the cause any time on the Diagnose tab. You'll be asked before the debrief if you haven't.</li>
        </ul>
        <div className="lab-brief-actions">
          <button className="btn-primary lab-start" onClick={onStart}><BellRing size={14} /> Take the page</button>
          {summary && summary.runs > 0 && (
            <span className="lab-tried">{summary.solved ? `Your best: resolved in ${fmtDur(summary.bestSec ?? 0)}` : `${summary.runs} ${summary.runs === 1 ? "try" : "tries"}, not resolved yet`}</span>
          )}
        </div>
      </section>
      <aside className="lab-brief-side">
        <h2>Concepts</h2>
        <p className="lab-concepts">{drill.concepts.map((c) => <span key={c}>{c}</span>)}</p>
        <h2>Based on</h2>
        <p className="lab-src">
          {drill.source.publisher}, {drill.source.date}. The full story is in the debrief, so read it after the drill.
        </p>
        {drill.scaleNote && <p className="lab-scale">{drill.scaleNote}</p>}
      </aside>
    </div>
  </div>
);

interface Props2 {
  drill: Drill;
  onBack: () => void;
  onAgain: () => void;
  onSaved: (s: LabSummary) => void;
}

const IncidentRun: React.FC<Props2> = ({ drill, onBack, onAgain, onSaved }) => {
  const simRef = useRef<Sim | null>(null);
  if (simRef.current === null) {
    const sim = new Sim(drill);
    // Start at the page: the calm minutes and the fault are already on the charts.
    for (let s = 1; s <= drill.maxSec && sim.alertAt === null; s++) sim.runUntil(s);
    simRef.current = sim;
  }
  const sim = simRef.current;
  const pageAt = sim.alertAt ?? 0;
  const [, setTick] = useState(0);
  const [speed, setSpeed] = useState<number>(4);
  const [phase, setPhase] = useState<Phase>("run");
  const [end, setEnd] = useState<{ reason: EndReason; sec: number } | null>(null);
  const [tab, setTab] = useState<"logs" | "changes" | "diagnose" | "hints">("logs");
  const [hints, setHints] = useState(0);
  const [diagTries, setDiagTries] = useState<number[]>([]);
  const [diagRight, setDiagRight] = useState<number | null>(null);
  const [firstTryRight, setFirstTryRight] = useState<boolean | null>(null);
  const [toast, setToast] = useState<{ ok: boolean; text: string } | null>(null);
  const logRef = useRef<HTMLDivElement>(null);

  const finish = useCallback((reason: EndReason) => {
    setEnd({ reason, sec: sim.sec });
    setSpeed(0);
    setPhase(diagRight === null ? "diagnose" : "prevent");
  }, [sim, diagRight]);

  useEffect(() => {
    if (phase !== "run" || speed === 0) return;
    const id = window.setInterval(() => {
      sim.runUntil(Math.min(drill.maxSec, sim.sec + (speed * TICK_MS) / 1000));
      setTick((t) => t + 1);
      if (sim.resolvedAt !== null) finish("resolved");
      else if (sim.sec >= drill.maxSec) finish("timeout");
    }, TICK_MS);
    return () => window.clearInterval(id);
  }, [phase, speed, sim, drill.maxSec, finish]);

  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [sim.logs.length, tab]);

  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(null), 4000);
    return () => window.clearTimeout(id);
  }, [toast]);

  const press = (a: ActionSpec) => {
    const r = sim.act(a.id);
    setToast(r.ok ? { ok: true, text: `${a.label}: ${r.text.toLowerCase()}` } : { ok: false, text: r.text });
    setTick((t) => t + 1);
  };

  const pickDiagnosis = (i: number) => {
    if (diagRight !== null || diagTries.includes(i)) return;
    const right = Boolean(drill.diagnose.options[i].correct);
    setDiagTries((t) => [...t, i]);
    if (firstTryRight === null) setFirstTryRight(right);
    if (right) setDiagRight(i);
  };

  const v = sim.last;
  const sloFlow = drill.slo.flow;
  const ok = v[`flow.${sloFlow}.success`];
  const chartWindow = Math.max(300, Math.min(sim.sec, 900));
  const marks = sim.history.filter((h) => h.ok && h.landsAt <= sim.t).map((h) => ({
    t: h.landsAt / 1000,
    label: drill.actions.find((a) => a.id === h.id)?.label ?? h.id,
  }));
  const groups = useMemo(() => {
    const m = new Map<string, ActionSpec[]>();
    for (const a of drill.actions) m.set(a.group ?? "Actions", [...(m.get(a.group ?? "Actions") ?? []), a]);
    return [...m.entries()];
  }, [drill]);
  const pending = new Map(sim.pending().map((p) => [p.id, p.landsAt]));
  const sinceStart = sim.sec - pageAt;
  const status = sim.resolvedAt !== null
    ? { kind: "ok", text: "Resolved" }
    : sim.holding > 0
    ? { kind: "warn", text: `Recovering: SLO held ${sim.holding} of ${drill.resolve.holdSec}s` }
    : { kind: "bad", text: `SLO broken: ${Number.isFinite(ok) ? Math.round(ok) : "–"}% of requests OK` };

  if (phase === "diagnose" || phase === "prevent" || phase === "debrief") {
    return (
      <WrapUp
        drill={drill}
        sim={sim}
        phase={phase}
        end={end!}
        diag={{ tries: diagTries, right: diagRight, firstTryRight }}
        hints={hints}
        onPickDiagnosis={pickDiagnosis}
        onPhase={setPhase}
        onBack={onBack}
        onAgain={onAgain}
        onSaved={onSaved}
      />
    );
  }

  return (
    <div className="lab-run">
      <header className="lab-bar">
        <button className="icon-btn" onClick={onBack} aria-label="Leave the drill" title="Leave the drill"><ArrowLeft size={14} /></button>
        <div className="lab-bar-title">
          <span className="lab-bar-name">{drill.title}</span>
          <span className="lab-bar-page"><Siren size={12} /> {drill.page.title}</span>
        </div>
        <span className="lab-clock" aria-label="Incident clock">{clock(drill.clockStart, sim.sec)}</span>
        <span className="lab-since">+{fmtDur(Math.max(0, sinceStart))} since the page</span>
        <span className="lab-status" data-kind={status.kind} title={drill.resolve.requireText}>{status.text}</span>
        <div className="lab-speed" role="group" aria-label="Simulation speed">
          <button className="chip-btn" data-active={speed === 0} onClick={() => setSpeed(0)} aria-label="Pause"><Pause size={12} /></button>
          {SPEEDS.map((s) => (
            <button key={s} className="chip-btn" data-active={speed === s} onClick={() => setSpeed(s)} aria-label={`Run at ${s} times speed`}>
              {s === 16 ? <FastForward size={12} /> : s === 1 ? <Play size={12} /> : null} {s}×
            </button>
          ))}
        </div>
        <button className="btn-secondary lab-giveup" onClick={() => finish("gave-up")}><Flag size={12} /> End drill</button>
      </header>

      <div className="lab-panes">
        <main className="lab-main">
          <section className="lab-diagram-wrap" aria-label="System">
            <LabDiagram drill={drill} v={v} />
          </section>
          <section className="lab-charts" aria-label="Dashboards">
            {drill.charts.map((c) => (
              <LabChart key={c.metric} spec={c} samples={sim.samples} pageAt={pageAt} marks={marks} window={chartWindow} />
            ))}
          </section>
          {drill.scaleNote && <p className="lab-scale">{drill.scaleNote}</p>}
        </main>

        <aside className="lab-side">
          <section className="lab-actions" aria-label="Actions">
            <h2>Act</h2>
            {groups.map(([g, list]) => (
              <div key={g} className="lab-action-group">
                <h3>{g}</h3>
                {list.map((a) => {
                  const lands = pending.get(a.id);
                  const spent = !sim.available(a);
                  return (
                    <button key={a.id} className="lab-action" onClick={() => press(a)} disabled={spent} data-pending={lands !== undefined}>
                      <span className="lab-action-label">{a.label}</span>
                      <span className="lab-action-detail">{a.detail}</span>
                      <span className="lab-action-meta">
                        {lands !== undefined
                          ? `Landing in ${fmtDur(Math.max(0, (lands - sim.t) / 1000))}`
                          : spent
                          ? "Done"
                          : a.takesSec > 0
                          ? `Takes ${fmtDur(a.takesSec)}`
                          : "Instant"}
                      </span>
                    </button>
                  );
                })}
              </div>
            ))}
            {toast && <div className="lab-toast" data-ok={toast.ok} role="status">{toast.ok ? <CheckCircle2 size={13} /> : <XCircle size={13} />} {toast.text}</div>}
          </section>

          <section className="lab-info">
            <div className="lab-tabs" role="tablist">
              {(["logs", "changes", "diagnose", "hints"] as const).map((t) => (
                <button key={t} role="tab" aria-selected={tab === t} className="chip-btn" data-active={tab === t} onClick={() => setTab(t)}>
                  {t === "logs" ? "Logs" : t === "changes" ? "Recent changes" : t === "diagnose" ? (diagRight !== null ? "Diagnosed ✓" : "Diagnose") : `Hints${hints ? ` (${hints})` : ""}`}
                </button>
              ))}
            </div>
            {tab === "logs" && (
              <div className="lab-log" ref={logRef} aria-live="polite">
                {sim.logs.map((l, i) => (
                  <div key={i} className="lab-log-line" data-level={l.level} data-you={l.text.startsWith("You:")}>
                    <span className="lab-log-t">{clock(drill.clockStart, l.t)}</span>
                    <span>{l.text}</span>
                  </div>
                ))}
              </div>
            )}
            {tab === "changes" && (
              <ul className="lab-changes">
                {[...drill.changes].filter((c) => c.at <= sim.sec).sort((a, b) => b.at - a.at).map((c, i) => (
                  <li key={i}>
                    <span className="lab-log-t">{relBefore(pageAt - c.at)}</span>
                    <span><strong>{c.who}:</strong> {c.text}</span>
                  </li>
                ))}
              </ul>
            )}
            {tab === "diagnose" && (
              <Diagnosis drill={drill} tries={diagTries} right={diagRight} onPick={pickDiagnosis} />
            )}
            {tab === "hints" && (
              <div className="lab-hints">
                {drill.hints.slice(0, hints).map((h, i) => <p key={i}><Lightbulb size={13} /> {h}</p>)}
                {hints < drill.hints.length ? (
                  <button className="btn-secondary" onClick={() => setHints((n) => n + 1)}>
                    {hints === 0 ? "Show a hint" : "Show another hint"}
                  </button>
                ) : (
                  <p className="lab-muted">That's every hint.</p>
                )}
                <p className="lab-muted">Hints are counted in your run, nothing else.</p>
              </div>
            )}
          </section>
        </aside>
      </div>
    </div>
  );
};

const Diagnosis: React.FC<{ drill: Drill; tries: number[]; right: number | null; onPick: (i: number) => void }> = ({ drill, tries, right, onPick }) => (
  <div className="lab-diagnose">
    <p className="lab-q">{drill.diagnose.question}</p>
    {drill.diagnose.options.map((o, i) => {
      const tried = tries.includes(i);
      const state = tried ? (o.correct ? "right" : "wrong") : undefined;
      return (
        <div key={i} className="lab-option-wrap">
          <button className="lab-option" data-state={state} disabled={tried || right !== null} onClick={() => onPick(i)}>
            {tried ? (o.correct ? <CheckCircle2 size={14} /> : <XCircle size={14} />) : <span className="lab-radio" />} {o.text}
          </button>
          {tried && <p className="lab-why">{o.why}</p>}
        </div>
      );
    })}
  </div>
);

interface WrapProps {
  drill: Drill;
  sim: Sim;
  phase: Phase;
  end: { reason: EndReason; sec: number };
  diag: { tries: number[]; right: number | null; firstTryRight: boolean | null };
  hints: number;
  onPickDiagnosis: (i: number) => void;
  onPhase: (p: Phase) => void;
  onBack: () => void;
  onAgain: () => void;
  onSaved: (s: LabSummary) => void;
}

const WrapUp: React.FC<WrapProps> = ({ drill, sim, phase, end, diag, hints, onPickDiagnosis, onPhase, onBack, onAgain, onSaved }) => {
  const [picked, setPicked] = useState<Set<number>>(new Set());
  const [checked, setChecked] = useState(false);
  const [saved, setSaved] = useState<"no" | "saving" | "yes" | "failed">("no");
  const pageAt = sim.alertAt ?? 0;
  const took = end.sec - pageAt;

  useEffect(() => {
    if (phase !== "debrief" || saved !== "no") return;
    setSaved("saving");
    labApi
      .saveRun(drill.id, {
        resolved: end.reason === "resolved",
        simSec: Math.round(took),
        actions: sim.history.map((h) => ({ id: h.id, at: Math.round(h.at / 1000 - pageAt), ok: h.ok })),
        diagnosisCorrect: Boolean(diag.firstTryRight),
        diagnosisTries: diag.tries.length,
        hintsUsed: hints,
      })
      .then((r) => {
        setSaved("yes");
        onSaved({ runs: r.runs.length, solved: r.solved, bestSec: r.bestSec });
      }, () => setSaved("failed"));
  }, [phase, saved, drill.id, end.reason, took, sim, pageAt, diag, hints, onSaved]);

  const headline =
    end.reason === "resolved"
      ? `Resolved ${fmtDur(took)} after the page`
      : end.reason === "timeout"
      ? `Still broken after ${fmtDur(took)}`
      : `You ended the drill ${fmtDur(took)} after the page`;
  const goodCount = drill.prevent.options.filter((o) => o.good).length;
  const rightPicks = drill.prevent.options.filter((o, i) => o.good === picked.has(i)).length;

  return (
    <div className="library-body lab-wrap">
      <button className="link-btn lab-back" onClick={onBack}><ArrowLeft size={13} /> All drills</button>
      <div className="lab-result" data-ok={end.reason === "resolved"}>
        {end.reason === "resolved" ? <CheckCircle2 size={18} /> : <AlertTriangle size={18} />}
        <div>
          <h1 className="lab-title">{headline}</h1>
          <p className="lab-muted">{drill.title}</p>
        </div>
      </div>

      <ol className="lab-steps" aria-label="Wrap-up steps">
        <li data-on={phase === "diagnose"} data-done={diag.right !== null}>Name the cause</li>
        <li data-on={phase === "prevent"} data-done={phase === "debrief"}>Follow-ups</li>
        <li data-on={phase === "debrief"}>What really happened</li>
      </ol>

      {phase === "diagnose" && (
        <section className="lab-card-block">
          <Diagnosis drill={drill} tries={diag.tries} right={diag.right} onPick={onPickDiagnosis} />
          <button className="btn-primary" disabled={diag.right === null} onClick={() => onPhase("prevent")}>Next: follow-ups</button>
        </section>
      )}

      {phase === "prevent" && (
        <section className="lab-card-block">
          <p className="lab-q">{drill.prevent.question}</p>
          {drill.prevent.options.map((o, i) => {
            const on = picked.has(i);
            const verdict = checked ? (o.good === on ? "right" : "wrong") : undefined;
            return (
              <div key={i} className="lab-option-wrap">
                <label className="lab-option lab-check" data-state={verdict}>
                  <input
                    type="checkbox"
                    checked={on}
                    disabled={checked}
                    onChange={() => setPicked((p) => {
                      const n = new Set(p);
                      if (n.has(i)) n.delete(i);
                      else n.add(i);
                      return n;
                    })}
                  />
                  {o.text}
                </label>
                {checked && <p className="lab-why">{o.good ? "Worth doing. " : "Wouldn't have helped much. "}{o.why}</p>}
              </div>
            );
          })}
          {!checked ? (
            <button className="btn-primary" onClick={() => setChecked(true)}>Check</button>
          ) : (
            <>
              <p className="lab-muted">{rightPicks} of {drill.prevent.options.length} right. {goodCount} of these are worth doing.</p>
              <button className="btn-primary" onClick={() => onPhase("debrief")}>See what really happened</button>
            </>
          )}
        </section>
      )}

      {phase === "debrief" && (
        <div className="lab-debrief">
          <section className="lab-card-block">
            <h2>Your run</h2>
            <ul className="lab-yours">
              <li>{end.reason === "resolved" ? `Resolved in ${fmtDur(took)} of simulated time.` : "Not resolved."} {diag.firstTryRight ? "Cause named on the first try." : `Cause named after ${diag.tries.length} tries.`} {hints ? `${hints} hint${hints > 1 ? "s" : ""} used.` : "No hints."}</li>
            </ul>
            <ol className="lab-timeline">
              <li><span className="lab-log-t">{clock(drill.clockStart, pageAt)}</span> Paged: {drill.page.title}</li>
              {sim.history.map((h, i) => {
                const a = drill.actions.find((x) => x.id === h.id);
                return (
                  <li key={i} data-ok={h.ok}>
                    <span className="lab-log-t">{clock(drill.clockStart, h.at / 1000)}</span>
                    {a?.label ?? h.id}
                    {!h.ok && <em> (rejected: {a?.failText ?? "failed"})</em>}
                  </li>
                );
              })}
              {end.reason === "resolved" && <li><span className="lab-log-t">{clock(drill.clockStart, end.sec)}</span> SLO held for {drill.resolve.holdSec}s: resolved</li>}
            </ol>
            <p className="lab-muted">{saved === "yes" ? "Saved to your lab history." : saved === "failed" ? "Couldn't save this run." : "Saving…"}</p>
          </section>
          <section className="lab-card-block">
            <h2>What really happened</h2>
            <p>{drill.debrief.whatHappened}</p>
            <ol className="lab-timeline lab-real">
              {drill.debrief.timeline.map((t, i) => <li key={i}><span className="lab-log-t">{t.when}</span> {t.text}</li>)}
            </ol>
            <h2>Takeaways</h2>
            <ul className="lab-lessons">{drill.debrief.lessons.map((l, i) => <li key={i}>{l}</li>)}</ul>
            <p className="lab-source">
              Source: <a href={drill.source.url} target="_blank" rel="noopener noreferrer">{drill.source.title} <ExternalLink size={11} /></a>, {drill.source.publisher}, {drill.source.date}.
              {" "}The drill simplifies the system and scales the numbers down; the mechanism is the one the postmortem describes.
            </p>
          </section>
          <div className="lab-brief-actions">
            <button className="btn-primary" onClick={onAgain}><RotateCcw size={13} /> Run it again</button>
            <button className="btn-secondary" onClick={onBack}>Back to the lab</button>
          </div>
        </div>
      )}
    </div>
  );
};
