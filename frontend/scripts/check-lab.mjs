// Runs every Failure lab drill's `checks` through the real simulation: plans marked `resolves: true`
// must end the incident before maxSec, and the others must not. Catches drills that a tuning change
// made unwinnable, or winnable by the wrong move.
//
//   node scripts/check-lab.mjs            (from frontend/)
//   node scripts/check-lab.mjs --verbose  (prints the timeline of each run)
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { build } from "esbuild";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const verbose = process.argv.includes("--verbose");
const only = process.argv.find((a) => a.startsWith("--drill="))?.slice(8);

const venvPy = [join(root, ".venv", "bin", "python"), join(root, ".venv", "Scripts", "python.exe")].find(existsSync);
const python = process.env.PYTHON ?? venvPy ?? "python3";
const drills = JSON.parse(execFileSync(python, ["-m", "backend.app.content.lab", "--json"], { cwd: root, encoding: "utf8" }));

const outfile = join(mkdtempSync(join(tmpdir(), "check-lab-")), "sim.mjs");
await build({ entryPoints: [join(here, "..", "src", "lab", "sim.ts")], bundle: true, format: "esm", platform: "node", outfile, logLevel: "error" });
const { simulatePlan, fmtDur } = await import(pathToFileURL(outfile).href);

let failures = 0;
for (const drill of drills) {
  if (only && drill.id !== only) continue;
  for (const check of drill.checks ?? []) {
    const t0 = Date.now();
    const sim = simulatePlan(drill, check.plan);
    const ms = Date.now() - t0;
    const resolved = sim.resolvedAt !== null;
    const ok = resolved === check.resolves && sim.alertAt !== null;
    if (!ok) failures++;
    const took = resolved ? `resolved ${fmtDur(sim.resolvedAt - sim.alertAt)} after the page` : `not resolved by ${fmtDur(drill.maxSec)}`;
    const alert = sim.alertAt === null ? "NO PAGE" : `page at ${sim.alertAt}s`;
    console.log(`${ok ? "ok  " : "FAIL"} ${drill.id} · ${check.name}: ${alert}, ${took} (${ms} ms)`);
    if (verbose || !ok) {
      const keys = drill.charts.map((c) => c.metric);
      for (const s of sim.samples.filter((x) => x.t % 30 === 0)) {
        console.log(`     t=${s.t}`, keys.map((k) => `${k.split(".").slice(1).join(".")}=${Math.round(s.v[k])}`).join(" "));
      }
      for (const l of sim.logs.filter((x) => x.text.startsWith("You:") || x.level === "error")) console.log(`     [${Math.round(l.t)}] ${l.text}`);
    }
  }
}
if (failures) {
  console.error(`${failures} lab check(s) failed`);
  process.exit(1);
}
console.log("All lab checks pass");
