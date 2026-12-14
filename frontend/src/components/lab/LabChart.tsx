import React from "react";
import type { Sample } from "../../lab/sim";
import type { ChartSpec } from "../../lab/types";

interface Props {
  spec: ChartSpec;
  samples: Sample[];
  /** Simulated second of the page, and of each change that landed, drawn as markers. */
  pageAt: number | null;
  marks: Array<{ t: number; label: string }>;
  /** How many seconds of history to show. */
  window: number;
}

const W = 300;
const H = 84;
const PAD_T = 6;
const PAD_B = 14;

export function fmtValue(v: number, unit: ChartSpec["unit"]): string {
  if (!Number.isFinite(v)) return "–";
  if (unit === "%") return `${v >= 99.5 && v < 100 ? v.toFixed(1) : Math.round(v)}%`;
  if (unit === "ms") return v >= 1000 ? `${(v / 1000).toFixed(1)}s` : `${Math.round(v)}ms`;
  if (unit === "rps") return `${Math.round(v)}/s`;
  return v >= 1000 ? `${(v / 1000).toFixed(1)}k` : `${Math.round(v)}`;
}

/** A small live line chart: last value large, the line below, the target dashed. */
export const LabChart: React.FC<Props> = ({ spec, samples, pageAt, marks, window }) => {
  const end = samples.length ? samples[samples.length - 1].t : 0;
  const start = Math.max(0, end - window);
  const pts = samples.filter((s) => s.t >= start);
  const vals = pts.map((s) => s.v[spec.metric]).filter((x) => Number.isFinite(x));
  let max = spec.unit === "%" ? 100 : Math.max(1, ...vals, spec.target ?? 0) * 1.15;
  if (spec.unit !== "%" && !vals.length) max = 1;
  const x = (t: number) => ((t - start) / Math.max(1, window)) * W;
  const y = (v: number) => PAD_T + (1 - Math.min(v, max) / max) * (H - PAD_T - PAD_B);
  let d = "";
  let pen = false;
  for (const s of pts) {
    const v = s.v[spec.metric];
    if (!Number.isFinite(v)) {
      pen = false;
      continue;
    }
    d += `${pen ? "L" : "M"}${x(s.t).toFixed(1)},${y(v).toFixed(1)}`;
    pen = true;
  }
  const last = pts.length ? pts[pts.length - 1].v[spec.metric] : NaN;
  const bad =
    spec.target !== undefined && Number.isFinite(last)
      ? spec.unit === "%" ? last < spec.target : last > spec.target
      : false;
  return (
    <figure className="lab-chart" data-bad={bad}>
      <figcaption>
        <span className="lab-chart-label">{spec.label}</span>
        <span className="lab-chart-value">{fmtValue(last, spec.unit)}</span>
      </figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label={`${spec.label}: ${fmtValue(last, spec.unit)}`}>
        <line className="lab-chart-base" x1={0} x2={W} y1={H - PAD_B} y2={H - PAD_B} />
        {spec.target !== undefined && <line className="lab-chart-target" x1={0} x2={W} y1={y(spec.target)} y2={y(spec.target)} />}
        {pageAt !== null && pageAt >= start && <line className="lab-chart-page" x1={x(pageAt)} x2={x(pageAt)} y1={0} y2={H - PAD_B} />}
        {marks.filter((m) => m.t >= start).map((m, i) => (
          <line key={i} className="lab-chart-mark" x1={x(m.t)} x2={x(m.t)} y1={0} y2={H - PAD_B}>
            <title>{m.label}</title>
          </line>
        ))}
        <path className="lab-chart-line" d={d} vectorEffect="non-scaling-stroke" />
        <text className="lab-chart-axis" x={2} y={H - 2}>{`-${Math.round((end - start) / 60)} min`}</text>
        <text className="lab-chart-axis" x={W - 2} y={H - 2} textAnchor="end">now</text>
      </svg>
    </figure>
  );
};
