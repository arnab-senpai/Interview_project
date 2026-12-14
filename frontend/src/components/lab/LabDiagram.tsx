import React, { useEffect, useState } from "react";

/** Phones get the diagram turned on its side: columns become rows. */
function useNarrow(): boolean {
  const q = "(max-width: 640px)";
  const [narrow, setNarrow] = useState(() => typeof window !== "undefined" && window.matchMedia?.(q).matches);
  useEffect(() => {
    const mq = window.matchMedia?.(q);
    if (!mq) return;
    const on = () => setNarrow(mq.matches);
    mq.addEventListener?.("change", on);
    return () => mq.removeEventListener?.("change", on);
  }, []);
  return Boolean(narrow);
}
import type { Drill } from "../../lab/types";

interface Props {
  drill: Drill;
  v: Record<string, number>;
}

type Health = "ok" | "warn" | "bad";

interface Node {
  id: string;
  label: string;
  at: [number, number];
  lines: string[];
  health: Health;
  kind: string;
}

const CW = 270;
const CH = 112;
const NW = 206;
const NH = 74;

const pct = (x: number) => (Number.isFinite(x) ? `${Math.round(x)}%` : "–");
const num = (x: number) => (!Number.isFinite(x) ? "–" : x >= 1000 ? `${(x / 1000).toFixed(1)}k` : `${Math.round(x)}`);

function nodes(drill: Drill, v: Record<string, number>): Node[] {
  const out: Node[] = [];
  const { system, slo } = drill;
  for (const f of system.flows) {
    const ok = v[`flow.${f.id}.success`];
    const admit = v[`flow.${f.id}.admit`];
    out.push({
      id: f.id, label: f.label, at: f.at, kind: "flow",
      lines: [`${num(v[`flow.${f.id}.rps`])}/s arriving`, `${pct(ok)} answered OK${Number.isFinite(admit) && admit < 100 ? ` · ${pct(admit)} let in` : ""}`],
      health: !Number.isFinite(ok) ? "ok" : f.id === slo.flow && ok < slo.successAtLeast * 100 ? (ok < 90 ? "bad" : "warn") : "ok",
    });
  }
  for (const s of system.stations) {
    const util = v[`station.${s.id}.util`];
    const q = v[`station.${s.id}.queue`];
    const rej = v[`station.${s.id}.rejected`];
    out.push({
      id: s.id, label: s.label, at: s.at, kind: s.kind,
      lines: [`${pct(util)} busy · ${num(v[`station.${s.id}.servers`])} workers`, `queue ${num(q)}${rej > 0 ? ` · ${num(rej)}/s refused` : ""}`],
      health: rej > 0 || util >= 97 ? "bad" : util >= 80 ? "warn" : "ok",
    });
  }
  for (const c of system.caches) {
    const hit = v[`cache.${c.id}.hit`];
    out.push({
      id: c.id, label: c.label, at: c.at, kind: "cache",
      lines: [`${pct(hit)} hit rate`, `${pct(v[`cache.${c.id}.valid`])} of keys cached`],
      health: hit < 50 ? "bad" : hit < 90 ? "warn" : "ok",
    });
  }
  for (const m of system.members) {
    const inPct = v[`members.${m.id}.in`];
    out.push({
      id: m.id, label: m.label, at: m.at, kind: "members",
      lines: [`${pct(inPct)} in service`, `${m.count} nodes · renew every ${m.renewEverySec}s`],
      health: inPct < 80 ? "bad" : inPct < 99 ? "warn" : "ok",
    });
  }
  return out;
}

/** The running system, one box per part, coloured by how it is doing this second. */
export const LabDiagram: React.FC<Props> = ({ drill, v }) => {
  const narrow = useNarrow();
  const list = nodes(drill, v).map((n) => (narrow ? { ...n, at: [n.at[1], n.at[0]] as [number, number] } : n));
  const byId = new Map(list.map((n) => [n.id, n]));
  const cols = Math.max(...list.map((n) => n.at[0])) + 1;
  const rows = Math.max(...list.map((n) => n.at[1])) + 1;
  const cx = (n: Node) => n.at[0] * CW + CW / 2;
  const cy = (n: Node) => n.at[1] * CH + CH / 2;
  return (
    <svg className="lab-diagram" viewBox={`0 0 ${cols * CW} ${rows * CH}`} style={{ width: cols * CW * (narrow ? 0.95 : 1.15) }} role="img" aria-label="The system, live">
      <defs>
        <marker id="lab-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" className="lab-arrow-head" />
        </marker>
      </defs>
      {drill.system.links.map((ln, i) => {
        const a = byId.get(ln.from);
        const b = byId.get(ln.to);
        if (!a || !b) return null;
        const [x1, y1, x2, y2] = clip(cx(a), cy(a), cx(b), cy(b));
        return (
          <g key={i} className="lab-link">
            <line x1={x1} y1={y1} x2={x2} y2={y2} markerEnd="url(#lab-arrow)" />
            {ln.label && (
              <text
                x={(x1 + x2) / 2 + (Math.abs(x2 - x1) < 1 ? 8 : 0)}
                y={(y1 + y2) / 2 + (Math.abs(x2 - x1) < 1 ? 4 : -7)}
                textAnchor={Math.abs(x2 - x1) < 1 ? "start" : "middle"}
              >
                {ln.label}
              </text>
            )}
          </g>
        );
      })}
      {list.map((n) => (
        <g key={n.id} className="lab-node" data-health={n.health} data-kind={n.kind} transform={`translate(${cx(n) - NW / 2},${cy(n) - NH / 2})`}>
          <rect width={NW} height={NH} rx={9} />
          <text className="lab-node-label" x={12} y={22}>{n.label}</text>
          {n.lines.map((l, i) => (
            <text key={i} className="lab-node-line" x={12} y={42 + i * 16}>{l}</text>
          ))}
          <circle className="lab-node-dot" cx={NW - 14} cy={16} r={4.5} />
        </g>
      ))}
    </svg>
  );
};

/** Shorten a centre-to-centre line so it starts and ends at the boxes' edges. */
function clip(x1: number, y1: number, x2: number, y2: number): [number, number, number, number] {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const f = (ddx: number, ddy: number) => {
    const tx = ddx === 0 ? Infinity : (NW / 2 + 4) / Math.abs(ddx);
    const ty = ddy === 0 ? Infinity : (NH / 2 + 4) / Math.abs(ddy);
    return Math.min(tx, ty);
  };
  const t = f(dx, dy);
  return [x1 + dx * t, y1 + dy * t, x2 - dx * t, y2 - dy * t];
}
