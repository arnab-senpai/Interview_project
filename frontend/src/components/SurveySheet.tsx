import React, { useEffect, useRef } from "react";
import { drawContours, type ContourOptions } from "../art/contours";

type Variant = "header" | "rest";

interface SurveySheetProps extends Partial<Omit<ContourOptions, "seed">> {
  seed: string;
  variant?: Variant;
  className?: string;
}

const PRESET: Record<Variant, Omit<ContourOptions, "seed">> = {
  header: { lift: 0.3, hills: 0, mark: null, levels: 12, scale: 170, fade: "left" },
  rest: { lift: 0.2, hills: 0, mark: null, levels: 7, scale: 180, fade: "edges", tilt: 1.1 },
};

function token(name: string, fallback: string) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

/**
 * A quiet, seeded contour sheet drawn behind a card. Decorative only: hidden from
 * assistive tech, no pointer events, drawn once per size/theme change.
 */
export const SurveySheet: React.FC<SurveySheetProps> = ({ seed, variant = "header", className, ...over }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const opts: ContourOptions = { ...PRESET[variant], ...over, seed };
  const key = JSON.stringify(opts);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    let frame = 0;
    const paint = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const { width, height } = canvas.getBoundingClientRect();
        if (width < 2 || height < 2) return;
        const dpr = Math.min(2, window.devicePixelRatio || 1);
        canvas.width = Math.round(width * dpr);
        canvas.height = Math.round(height * dpr);
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, width, height);
        drawContours(ctx, width, height, opts, {
          ink: token("--ink-muted", "#655e53"),
          accent: token("--accent", "#3e5c94"),
          grid: token("--grid-line", "rgba(42,38,32,0.08)"),
        });
        canvas.dataset.ready = "true";
      });
    };
    paint();
    let lastW = 0;
    const ro = new ResizeObserver(([e]) => {
      const w = Math.round(e.contentRect.width);
      if (w !== lastW) {
        lastW = w;
        paint();
      }
    });
    ro.observe(canvas);
    const mo = new MutationObserver(paint);
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => {
      cancelAnimationFrame(frame);
      ro.disconnect();
      mo.disconnect();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return <canvas ref={ref} className={`survey-sheet survey-${variant}${className ? ` ${className}` : ""}`} aria-hidden="true" />;
};
