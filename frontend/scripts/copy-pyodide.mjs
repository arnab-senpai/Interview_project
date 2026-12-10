// Copies the Pyodide runtime (Python compiled to WebAssembly) from node_modules into public/pyodide,
// so the app serves it itself: lesson exercises run learners' Python in the browser, and the office
// network may block CDNs. Runs before dev and build; public/pyodide is not committed.
import { copyFileSync, existsSync, mkdirSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const from = join(root, "node_modules", "pyodide");
const to = join(root, "public", "pyodide");
const files = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];

if (!existsSync(from)) {
  console.error("copy-pyodide: node_modules/pyodide is missing; run npm ci first");
  process.exit(1);
}
mkdirSync(to, { recursive: true });
for (const f of files) {
  const src = join(from, f);
  const dst = join(to, f);
  if (!existsSync(dst) || statSync(dst).size !== statSync(src).size || statSync(dst).mtimeMs < statSync(src).mtimeMs) {
    copyFileSync(src, dst);
  }
}
console.log(`copy-pyodide: ${files.length} files in public/pyodide`);
