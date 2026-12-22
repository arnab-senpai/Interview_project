import { CircleCheck, CircleX } from "lucide-react";
import type { Chart, Report } from "../../api/build";

/** Every run as one small square, so a loss looks like what it is. */
function RunGrid({ cells, label }: { cells: string; label: string }) {
  const cols = 50;
  const path = (c: string) => [...cells].map((g, i) => (g === c ? `M${(i % cols) * 10 + 1} ${Math.floor(i / cols) * 10 + 1}h8v8h-8z` : "")).join("");
  return (
    <svg className="bf-grid" viewBox={`0 0 ${cols * 10} ${Math.ceil(cells.length / cols) * 10}`} role="img" aria-label={label}>
      <path className="bf-ok" d={path(".")} />
      <path className="bf-bad" d={path("x")} />
    </svg>
  );
}

const W = 520;
const H = 200;
const BOX = { left: 68, right: 12, top: 12, bottom: 34 };

/** Lines on a scale where each gridline is ten times the one below, so 10 ms and 2 s both stay readable. */
function RunChart({ chart }: { chart: Chart }) {
  const all = chart.lines.flatMap((l) => l.points);
  const values = [...all.map((p) => p[1]), ...(chart.goal ? [chart.goal.value] : [])];
  const low = Math.floor(Math.log10(Math.max(0.1, Math.min(...values))));
  const high = Math.max(low + 1, Math.ceil(Math.log10(Math.max(...values, 0.1))));
  const maxX = Math.max(...all.map((p) => p[0]));
  const x = (v: number) => BOX.left + (v / maxX) * (W - BOX.left - BOX.right);
  const y = (v: number) => H - BOX.bottom - ((Math.log10(Math.max(v, 10 ** low)) - low) / (high - low)) * (H - BOX.top - BOX.bottom);
  const show = (v: number) => v.toLocaleString("en-IN");
  const ticks = Array.from({ length: high - low + 1 }, (_, i) => 10 ** (low + i));
  const last = (l: Chart["lines"][number]) => l.points[l.points.length - 1];
  return (
    <figure className="bf-chart">
      <figcaption>{chart.title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={chart.lines.map((l) => `${l.name}: ${show(Math.round(last(l)[1]))} ${chart.unit} at ${show(last(l)[0])} ${chart.x}`).join(". ")}>
        {ticks.map((t) => (
          <g key={t}>
            <path className="bf-gridline" d={`M${BOX.left} ${y(t)}H${W - BOX.right}`} />
            <text x={BOX.left - 6} y={y(t) + 4} textAnchor="end">
              {show(t)} {chart.unit}
            </text>
          </g>
        ))}
        {chart.goal && <path className="bf-goal" d={`M${BOX.left} ${y(chart.goal.value)}H${W - BOX.right}`} />}
        {chart.lines.map((l) => (
          <path key={l.name} className="bf-line" data-main={l.main} d={l.points.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)} ${y(p[1]).toFixed(1)}`).join("")} />
        ))}
        <text x={BOX.left} y={H - 10}>
          0
        </text>
        <text x={W - BOX.right} y={H - 10} textAnchor="end">
          {show(maxX)} {chart.x}
        </text>
      </svg>
      <p className="bf-legend">
        {chart.lines.map((l) => (
          <span key={l.name}>
            <i data-main={l.main} /> {l.name}
          </span>
        ))}
        {chart.goal && (
          <span>
            <i data-goal /> {chart.goal.label}
          </span>
        )}
        <span>Each line up is ten times more.</span>
      </p>
    </figure>
  );
}

export function RunReport({ report: r }: { report: Report }) {
  return (
    <>
      <section className="bf" data-ok={r.ok} role="status">
        <h3>
          {r.ok ? <CircleCheck size={17} aria-hidden /> : <CircleX size={17} aria-hidden />}
          {r.title}
        </h3>
        {r.text && <p>{r.text}</p>}
        {r.grid && <RunGrid {...r.grid} />}
        {r.chart && <RunChart chart={r.chart} />}
        {r.stats && (
          <dl className="bf-stats">
            {r.stats.map((s) => (
              <div key={s.label}>
                <dt>{s.label}</dt>
                <dd data-bad={!!s.bad}>{s.value}</dd>
              </div>
            ))}
          </dl>
        )}
        {r.example && (
          <div className="bf-example">
            <strong>{r.example.title}.</strong> {r.example.text}
            {r.example.file && (
              <div className="bf-file">
                <span>{r.example.fileLabel}</span>
                <pre>{r.example.file}</pre>
              </div>
            )}
          </div>
        )}
      </section>
      {r.goals && (
        <section className="bf bf-speed">
          <h3>{r.goals.title}</h3>
          <table>
            <thead>
              <tr>
                <th scope="col">Test</th>
                <th scope="col">Your code</th>
                <th scope="col">Goal by sprint 3</th>
              </tr>
            </thead>
            <tbody>
              {r.goals.rows.map((g) => (
                <tr key={g.label}>
                  <th scope="row">{g.label}</th>
                  <td data-ok={g.ok}>
                    {g.ok ? <CircleCheck size={13} aria-label="meets the goal" /> : <CircleX size={13} aria-label="misses the goal" />} {g.value}
                  </td>
                  <td>{g.need}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="bf-note">{r.goals.note}</p>
        </section>
      )}
    </>
  );
}
