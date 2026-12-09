/**
 * "Survey Sheet": seeded topographic contours for quiet page accents.
 *
 * A height field is built from value-noise fBm plus one low hill per streak day,
 * then traced into isolines with marching squares. Every fifth line is an index
 * contour (slightly heavier), as on a survey map. One line, at the height of
 * today's progress, is drawn in the accent colour. Same seed, same sheet.
 *
 * Plain canvas, no dependencies, drawn once (no animation loop).
 */

export interface ContourOptions {
  seed: string;
  /** 0..1, how far the terrain has risen (readiness / week progress). */
  lift: number;
  /** Consecutive study days; each adds a small hill with a benchmark mark. */
  hills: number;
  /** 0..1, the level drawn in accent. null for none. */
  mark: number | null;
  /** Number of contour levels. */
  levels: number;
  /** Feature scale in CSS px; larger is calmer. */
  scale: number;
  /** Where the sheet fades out so text stays clean. */
  fade: "left" | "edges" | "none";
  /** Ring the highest hill (session complete). */
  summit?: boolean;
  /** Vertical slope added to the field; turns contours into calm horizontal bands. */
  tilt?: number;
}

export interface ContourColors {
  ink: string;
  accent: string;
  grid: string;
}

export function hash(str: string): number {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export function mulberry32(a: number) {
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function makeNoise(rand: () => number) {
  const perm = new Uint8Array(512);
  const vals = new Float32Array(256);
  const p = Array.from({ length: 256 }, (_, i) => i);
  for (let i = 255; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [p[i], p[j]] = [p[j], p[i]];
  }
  for (let i = 0; i < 512; i++) perm[i] = p[i & 255];
  for (let i = 0; i < 256; i++) vals[i] = rand();
  const fade = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);
  const v = (x: number, y: number) => vals[perm[(x & 255) + perm[y & 255]]];
  const noise = (x: number, y: number) => {
    const xi = Math.floor(x);
    const yi = Math.floor(y);
    const u = fade(x - xi);
    const w = fade(y - yi);
    const a = v(xi, yi) + (v(xi + 1, yi) - v(xi, yi)) * u;
    const b = v(xi, yi + 1) + (v(xi + 1, yi + 1) - v(xi, yi + 1)) * u;
    return a + (b - a) * w;
  };
  return (x: number, y: number) => {
    let sum = 0;
    let amp = 0.5;
    let f = 1;
    for (let o = 0; o < 4; o++) {
      sum += noise(x * f + o * 17.3, y * f - o * 9.1) * amp;
      amp *= 0.5;
      f *= 2.03;
    }
    return sum / 0.9375;
  };
}

interface Hill {
  x: number;
  y: number;
  r: number;
  h: number;
}

/** Draws the sheet into ctx at CSS size w x h (ctx already scaled for DPR). */
export function drawContours(ctx: CanvasRenderingContext2D, w: number, h: number, o: ContourOptions, c: ContourColors) {
  const rand = mulberry32(hash(o.seed));
  const fbm = makeNoise(rand);
  const lift = Math.max(0, Math.min(1, o.lift));
  const ox = rand() * 100;
  const oy = rand() * 100;

  // Hills sit in the visible part of the sheet, away from the faded side.
  const nh = Math.min(7, Math.max(0, Math.floor(o.hills)));
  const xmin = o.fade === "left" ? 0.6 : 0.12;
  const hills: Hill[] = [];
  const r0 = Math.min(w, h * 3) * 0.1;
  for (let i = 0, tries = 0; i < nh && tries < 200; tries++) {
    const k = {
      x: w * (xmin + rand() * (0.95 - xmin)),
      y: h * (0.2 + rand() * 0.6),
      r: r0 * (1 + rand() * 0.8),
      h: 0.18 + (0.04 * i) / Math.max(1, nh - 1) + rand() * 0.06,
    };
    // Keep benchmarks apart so each day reads as its own hill.
    if (hills.some((o) => Math.hypot(o.x - k.x, o.y - k.y) < r0 * 1.3)) continue;
    hills.push(k);
    i++;
  }
  const tilt = o.tilt ?? 0;

  const cell = 5;
  const cols = Math.ceil(w / cell) + 1;
  const rows = Math.ceil(h / cell) + 1;
  const field = new Float32Array(cols * rows);
  const amp = 0.45 + 0.55 * lift;
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      const x = i * cell;
      const y = j * cell;
      let z = fbm(ox + x / o.scale, oy + y / o.scale) * amp + (tilt * y) / h;
      for (const k of hills) {
        const dx = (x - k.x) / k.r;
        const dy = (y - k.y) / k.r;
        z += k.h * Math.exp(-(dx * dx + dy * dy));
      }
      field[j * cols + i] = z;
    }
  }

  // Graph-paper dots.
  ctx.fillStyle = c.grid;
  const g = 16;
  for (let y = g / 2; y < h; y += g) for (let x = g / 2; x < w; x += g) ctx.fillRect(x - 0.5, y - 0.5, 1.2, 1.2);

  let lo = Infinity;
  let hi = -Infinity;
  for (const z of field) {
    if (z < lo) lo = z;
    if (z > hi) hi = z;
  }
  const span = hi - lo || 1;
  const levels = Math.max(3, Math.round(o.levels));

  const trace = (t: number) => traceIsoline(ctx, field, cols, rows, cell, t);

  ctx.lineCap = "round";
  ctx.strokeStyle = c.ink;
  for (let k = 1; k < levels; k++) {
    const index = k % 5 === 0;
    ctx.globalAlpha = index ? 0.5 : 0.28;
    ctx.lineWidth = index ? 1.1 : 0.75;
    trace(lo + (span * k) / levels);
  }

  if (o.mark !== null && o.mark > 0) {
    ctx.globalAlpha = 0.85;
    ctx.strokeStyle = c.accent;
    ctx.lineWidth = 1.4;
    trace(lo + span * (0.12 + 0.76 * Math.min(1, o.mark)));
  }

  // Benchmarks: a small cross on each hill, one per study day.
  ctx.globalAlpha = 0.55;
  ctx.strokeStyle = c.ink;
  ctx.lineWidth = 1;
  for (const k of hills) {
    ctx.beginPath();
    ctx.moveTo(k.x - 3, k.y);
    ctx.lineTo(k.x + 3, k.y);
    ctx.moveTo(k.x, k.y - 3);
    ctx.lineTo(k.x, k.y + 3);
    ctx.stroke();
  }

  if (o.summit && hills.length) {
    const at = (k: Hill) => field[Math.min(rows - 1, Math.round(k.y / cell)) * cols + Math.min(cols - 1, Math.round(k.x / cell))];
    const top = hills.reduce((m, k) => (at(k) > at(m) ? k : m), hills[0]);
    ctx.globalAlpha = 0.9;
    ctx.strokeStyle = c.accent;
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    ctx.arc(top.x, top.y, 7, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.globalAlpha = 1;

  // Fade the sheet out where text sits.
  if (o.fade !== "none") {
    ctx.globalCompositeOperation = "destination-in";
    const grad = ctx.createLinearGradient(0, 0, w, 0);
    if (o.fade === "left") {
      grad.addColorStop(0, "rgba(0,0,0,0)");
      grad.addColorStop(0.42, "rgba(0,0,0,0)");
      grad.addColorStop(0.78, "rgba(0,0,0,1)");
      grad.addColorStop(1, "rgba(0,0,0,1)");
    } else {
      grad.addColorStop(0, "rgba(0,0,0,0)");
      grad.addColorStop(0.2, "rgba(0,0,0,1)");
      grad.addColorStop(0.8, "rgba(0,0,0,1)");
      grad.addColorStop(1, "rgba(0,0,0,0)");
    }
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);
    ctx.globalCompositeOperation = "source-over";
  }
}

/** Strokes one isoline of a cols x rows height field sampled every `cell` px (marching squares). */
export function traceIsoline(ctx: CanvasRenderingContext2D, field: Float32Array, cols: number, rows: number, cell: number, t: number) {
  ctx.beginPath();
  for (let j = 0; j < rows - 1; j++) {
    for (let i = 0; i < cols - 1; i++) {
      const a = field[j * cols + i];
      const b = field[j * cols + i + 1];
      const cc = field[(j + 1) * cols + i + 1];
      const d = field[(j + 1) * cols + i];
      const idx = (a > t ? 8 : 0) | (b > t ? 4 : 0) | (cc > t ? 2 : 0) | (d > t ? 1 : 0);
      if (idx === 0 || idx === 15) continue;
      const x = i * cell;
      const y = j * cell;
      const tx = x + ((t - a) / (b - a)) * cell;
      const ry = y + ((t - b) / (cc - b)) * cell;
      const bx = x + ((t - d) / (cc - d)) * cell;
      const ly = y + ((t - a) / (d - a)) * cell;
      switch (idx) {
        case 1: case 14: ctx.moveTo(x, ly); ctx.lineTo(bx, y + cell); break;
        case 2: case 13: ctx.moveTo(bx, y + cell); ctx.lineTo(x + cell, ry); break;
        case 3: case 12: ctx.moveTo(x, ly); ctx.lineTo(x + cell, ry); break;
        case 4: case 11: ctx.moveTo(tx, y); ctx.lineTo(x + cell, ry); break;
        case 6: case 9: ctx.moveTo(tx, y); ctx.lineTo(bx, y + cell); break;
        case 7: case 8: ctx.moveTo(x, ly); ctx.lineTo(tx, y); break;
        case 5: ctx.moveTo(x, ly); ctx.lineTo(tx, y); ctx.moveTo(bx, y + cell); ctx.lineTo(x + cell, ry); break;
        case 10: ctx.moveTo(x, ly); ctx.lineTo(bx, y + cell); ctx.moveTo(tx, y); ctx.lineTo(x + cell, ry); break;
      }
    }
  }
  ctx.stroke();
}
