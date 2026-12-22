import { useEffect, useRef } from "react";
import CodeBlock from "../CodeBlock";

const LINE = 20; // px; the same as --lit-line in index.css
const PAD = 8;

/** Read-only Python with the running lines lit, scrolled so they stay in view. Lines count from 1. */
export function LitCode({ code, lit, label }: { code: string; lit: number[]; label: string }) {
  const box = useRef<HTMLDivElement>(null);
  const key = lit.join();
  useEffect(() => {
    const el = box.current;
    if (!el || !key) return;
    const lines = key.split(",").map(Number);
    const top = PAD + (lines[0] - 1) * LINE;
    const bottom = PAD + lines[lines.length - 1] * LINE;
    if (top >= el.scrollTop && bottom <= el.scrollTop + el.clientHeight) return;
    // Only this box scrolls, never the lesson around it.
    el.scrollTo({ top: Math.max(0, top - 2 * LINE) });
  }, [key]);
  return (
    <div className="lit-code" ref={box} role="group" aria-label={label} tabIndex={0}>
      <div className="lit-code-in">
        {lit.map((n) => (
          <i key={n} className="lit-line" style={{ top: PAD + (n - 1) * LINE }} aria-hidden />
        ))}
        <CodeBlock code={code.replace(/\n+$/, "")} lang="python" />
      </div>
    </div>
  );
}
