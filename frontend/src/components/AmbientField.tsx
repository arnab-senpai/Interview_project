import React, { useEffect, useRef } from "react";
import { makeNoise, mulberry32, hash, traceIsoline } from "../art/contours";

/**
 * The Survey Sheet, slowly alive, behind the whole app.
 *
 * The terrain is two layers of value noise: a fixed base and a slow second
 * layer that drifts, so the contours breathe rather than slide. The pointer
 * presses a soft hill into the sheet that follows with lag and settles back
 * when the hand rests. Cards keep their own surface, so lines show only in the
 * margins and gaps, never under the text being read.
 *
 * Cost control: about 10 frames a second on a coarse grid, nothing while the
 * tab is hidden, and a single still frame when the OS asks for reduced motion.
 */

const FPS = 10;
const CELL = 12;
const LEVELS = [0.26, 0.32, 0.38, 0.44, 0.5, 0.56, 0.62, 0.68, 0.74];
const INDEX_LEVEL = 0.5;

function token(name: string, fallback: string) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

export const AmbientField: React.FC<{ quiet?: boolean }> = ({ quiet }) => {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const seed = new Date().toISOString().slice(0, 10);
    const rand = mulberry32(hash(`ambient:${seed}`));
    const base = makeNoise(rand);
    const drift = makeNoise(rand);
    const ox = rand() * 100;
    const oy = rand() * 100;

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let colors = { ink: "", accent: "", grid: "" };
    const readColors = () => {
      colors = {
        ink: token("--ink-muted", "#655e53"),
        accent: token("--accent", "#3e5c94"),
        grid: token("--grid-line", "rgba(42,38,32,0.08)"),
      };
    };
    readColors();

    let w = 0;
    let h = 0;
    let cols = 0;
    let rows = 0;
    let field = new Float32Array(0);
    const resize = () => {
      w = window.innerWidth;
      h = window.innerHeight;
      const dpr = Math.min(1.5, window.devicePixelRatio || 1);
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      cols = Math.ceil(w / CELL) + 2;
      rows = Math.ceil(h / CELL) + 2;
      field = new Float32Array(cols * rows);
    };
    resize();

    // Pointer hill, eased towards the pointer; its height fades when the pointer rests.
    const target = { x: w * 0.7, y: h * 0.4, lastMove: -1e9 };
    const hill = { x: target.x, y: target.y, h: 0 };
    const onMove = (e: PointerEvent) => {
      target.x = e.clientX;
      target.y = e.clientY;
      target.lastMove = performance.now();
    };

    const draw = (time: number) => {
      const t = time / 1000;
      const active = time - target.lastMove < 4000 ? 1 : 0;
      hill.x += (target.x - hill.x) * 0.08;
      hill.y += (target.y - hill.y) * 0.08;
      hill.h += (active * 0.09 - hill.h) * 0.05;
      const r = Math.min(w, h) * 0.16;
      const inv = 1 / (r * r);

      for (let j = 0; j < rows; j++) {
        const y = j * CELL;
        for (let i = 0; i < cols; i++) {
          const x = i * CELL;
          let z = base(ox + x / 420, oy + y / 420) * 0.8 + drift(ox + x / 260 + t * 0.006, oy + y / 260 - t * 0.004) * 0.2;
          if (hill.h > 0.001) {
            const dx = x - hill.x;
            const dy = y - hill.y;
            z += hill.h * Math.exp(-(dx * dx + dy * dy) * inv);
          }
          field[j * cols + i] = z;
        }
      }

      ctx.clearRect(0, 0, w, h);
      ctx.lineCap = "round";
      ctx.strokeStyle = colors.ink;
      for (const lv of LEVELS) {
        const index = lv === INDEX_LEVEL;
        ctx.globalAlpha = index ? 0.3 : 0.17;
        ctx.lineWidth = index ? 1.1 : 0.8;
        traceIsoline(ctx, field, cols, rows, CELL, lv);
      }
      // One line in the accent colour, a little above the middle of the range.
      ctx.globalAlpha = 0.28;
      ctx.strokeStyle = colors.accent;
      ctx.lineWidth = 1.2;
      traceIsoline(ctx, field, cols, rows, CELL, 0.59);
      ctx.globalAlpha = 1;
      canvas.dataset.ready = "true";
    };

    let raf = 0;
    let last = 0;
    const loop = (time: number) => {
      raf = requestAnimationFrame(loop);
      if (time - last < 1000 / FPS) return;
      last = time;
      draw(time);
    };
    const start = () => {
      cancelAnimationFrame(raf);
      if (reduce.matches) {
        draw(0);
        return;
      }
      raf = requestAnimationFrame(loop);
    };
    const onVisibility = () => {
      if (document.hidden) cancelAnimationFrame(raf);
      else start();
    };
    const onResize = () => {
      resize();
      draw(performance.now());
    };

    start();
    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("resize", onResize);
    document.addEventListener("visibilitychange", onVisibility);
    reduce.addEventListener("change", start);
    const mo = new MutationObserver(() => {
      readColors();
      draw(performance.now());
    });
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("resize", onResize);
      document.removeEventListener("visibilitychange", onVisibility);
      reduce.removeEventListener("change", start);
      mo.disconnect();
    };
  }, []);

  return <canvas ref={ref} className={`ambient-field${quiet ? " quiet" : ""}`} aria-hidden="true" />;
};
