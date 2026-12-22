import { CircleCheck, CircleX } from "lucide-react";
import type { Failures, Speed, BuildModule } from "../../api/build";

const n = (x: number) => x.toLocaleString("en-IN");

/** Every power cut as one small square, so a loss looks like what it is. */
function CutGrid({ grid }: { grid: string }) {
  const cols = 50;
  const path = (c: string) =>
    [...grid].map((g, i) => (g === c ? `M${(i % cols) * 10 + 1} ${Math.floor(i / cols) * 10 + 1}h8v8h-8z` : "")).join("");
  const bad = [...grid].filter((g) => g === "x").length;
  return (
    <svg className="bf-grid" viewBox={`0 0 ${cols * 10} ${Math.ceil(grid.length / cols) * 10}`} role="img" aria-label={`${bad} of ${grid.length} power cuts went wrong`}>
      <path className="bf-ok" d={path(".")} />
      <path className="bf-bad" d={path("x")} />
    </svg>
  );
}

export function FailureReport({ f }: { f: Failures }) {
  if (f.confirmed === 0) {
    return (
      <section className="bf" data-ok={false}>
        <h3>
          <CircleX size={17} aria-hidden /> No customer was ever told
        </h3>
        <p>Your store never called confirm() in the failure run, so there was nothing to lose or keep.</p>
      </section>
    );
  }
  const badRuns = [...f.grid].filter((g) => g === "x").length;
  const e = f.example;
  return (
    <section className="bf" data-ok={f.survived} role="status">
      <h3>
        {f.survived ? <CircleCheck size={17} aria-hidden /> : <CircleX size={17} aria-hidden />}
        {f.survived ? `Nothing lost in ${n(f.runs)} power cuts` : `${n(badRuns)} of ${n(f.runs)} power cuts went wrong`}
      </h3>
      <CutGrid grid={f.grid} />
      <dl className="bf-stats">
        <div>
          <dt>Orders confirmed</dt>
          <dd>{n(f.confirmed)}</dd>
        </div>
        <div>
          <dt>Confirmed, then lost</dt>
          <dd data-bad={f.lost > 0}>{n(f.lost)}</dd>
        </div>
        <div>
          <dt>Runs with a wrong order</dt>
          <dd data-bad={f.wrongRuns > 0}>{n(f.wrongRuns)}</dd>
        </div>
        <div>
          <dt>Runs that couldn't restart</dt>
          <dd data-bad={f.crashedRuns > 0}>{n(f.crashedRuns)}</dd>
        </div>
      </dl>
      {e && (
        <div className="bf-example">
          <strong>One of them{e.cut === 2 ? ", after a second power cut" : ""}.</strong>{" "}
          {e.error ? (
            <>
              The store could not start again: <code>{e.error}</code>.{" "}
            </>
          ) : null}
          {e.missingCount > 0
            ? `${e.confirmed} customers had been told "Order placed". ${e.missing.join(", ")}${e.missingCount > e.missing.length ? " and more" : ""} did not come back.`
            : e.wrong.length > 0
              ? `${e.wrong.join(", ")} came back with the wrong amount, or was never placed.`
              : null}
          <div className="bf-file">
            <span>The end of the file after the cut</span>
            <pre>{e.file || "(empty)"}</pre>
          </div>
        </div>
      )}
    </section>
  );
}

export function meetsTargets(s: Speed, t: BuildModule["targets"]): boolean {
  return s.stuck === 0 && s.perSecond >= t.perSecond && (s.saleMs ?? Infinity) <= t.saleMs && (s.quietMs ?? Infinity) <= t.quietMs;
}

export const ms = (v: number | null) => (v == null ? "never" : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${Math.round(v)} ms`);

export function SpeedReport({ s, t }: { s: Speed; t: BuildModule["targets"] }) {
  const rows = [
    { label: "Flat out", value: `${n(s.perSecond)} orders a second`, need: `at least ${n(t.perSecond)}`, ok: s.perSecond >= t.perSecond },
    { label: "Wait in a flash sale", value: ms(s.saleMs), need: `at most ${t.saleMs} ms`, ok: s.saleMs != null && s.saleMs <= t.saleMs },
    { label: "Wait at a normal dinner", value: ms(s.quietMs), need: `at most ${t.quietMs} ms`, ok: s.quietMs != null && s.quietMs <= t.quietMs },
  ];
  return (
    <section className="bf bf-speed">
      <h3>How fast it is</h3>
      <table>
        <thead>
          <tr>
            <th scope="col">Test</th>
            <th scope="col">Your store</th>
            <th scope="col">Goal by sprint 3</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.label}>
              <th scope="row">{r.label}</th>
              <td data-ok={r.ok}>
                {r.ok ? <CircleCheck size={13} aria-label="meets the goal" /> : <CircleX size={13} aria-label="misses the goal" />} {r.value}
              </td>
              <td>{r.need}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {s.stuck > 0 && <p className="bf-stuck">{n(s.stuck)} customers were never told anything. Check what happens to a group that doesn't fill.</p>}
      <p className="bf-note">Waits are what 99 of 100 customers get. The disk is simulated: a sync takes 5 ms.</p>
    </section>
  );
}
