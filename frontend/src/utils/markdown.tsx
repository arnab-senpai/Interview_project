import React from "react";
import { renderInlineCode } from "./format";

function renderInlineFormatting(line: string): React.ReactNode {
  // ==highlight== (written by the note editor) wraps whatever formatting is inside it.
  if (line.includes("==")) {
    const parts = line.split(/(==[^=]+==)/g);
    if (parts.length > 1) {
      return parts.map((seg, i) =>
        seg.startsWith("==") && seg.endsWith("==") && seg.length > 4 ? (
          <mark key={i}>{renderBoldAndCode(seg.slice(2, -2))}</mark>
        ) : (
          <React.Fragment key={i}>{renderBoldAndCode(seg)}</React.Fragment>
        ),
      );
    }
  }
  return renderBoldAndCode(line);
}

function renderBoldAndCode(line: string): React.ReactNode {
  // Handle **bold** and `inline code` cleanly via safe React elements
  const boldParts = line.split(/(\*\*[^*]+\*\*)/g);
  return boldParts.map((seg, i) => {
    if (seg.startsWith("**") && seg.endsWith("**") && seg.length > 4) {
      return <strong key={i}>{renderInlineCode(seg.slice(2, -2))}</strong>;
    }
    return <React.Fragment key={i}>{renderInlineCode(seg)}</React.Fragment>;
  });
}

/** **bold** and `code` inside one line of text, such as a heading or a question. */
export function renderInline(line: string): React.ReactNode {
  return renderInlineFormatting(line);
}

export interface MarkdownOptions {
  /** Render fenced code with this instead of the plain block (guides use syntax colour). */
  code?: (code: string, lang: string, key: string) => React.ReactNode;
  /** Give "## " headings an id from headingId(), so an outline can link and track them. */
  headingIds?: boolean;
  /**
   * Replace a figure (fenced code or a pipe table) with something else, such as a chip that points at a
   * side pane. n counts figures in document order, the same order extractFigures() returns them in.
   * Return null to render the figure as usual.
   */
  figure?: (n: number, key: string) => React.ReactNode | null;
  /**
   * Draw a lesson block (`:::think`, `:::qa`, `:::exercise Title` up to a closing `:::`). Without it the
   * block's inside renders as plain Markdown. Lesson blocks are never figures: an exercise's answer must
   * not show up in the side pane.
   */
  lesson?: (block: LessonBlock, key: string) => React.ReactNode;
}

export const LESSON_BLOCKS = ["think", "qa", "exercise"] as const;
export interface LessonBlock {
  kind: (typeof LESSON_BLOCKS)[number];
  /** Text after the block name on the opening line, such as an exercise's title. */
  title: string;
  /** The Markdown inside the block. */
  body: string;
  /** The block's position among the lesson blocks of the same document, from 0. */
  n: number;
}

const LESSON_OPEN = /^:::(think|qa|exercise)\b\s*(.*)$/;

/** Reads a lesson block that opens at lines[i]; returns it and the index after its closing `:::`. */
function readLessonBlock(lines: string[], i: number, n: number): { block: LessonBlock; next: number } | null {
  const m = LESSON_OPEN.exec(lines[i].trim());
  if (!m) return null;
  const body: string[] = [];
  let j = i + 1;
  let inFence = false;
  while (j < lines.length) {
    const t = lines[j].trim();
    if (t.startsWith("```")) inFence = !inFence;
    if (!inFence && t === ":::") break;
    body.push(lines[j]);
    j++;
  }
  return { block: { kind: m[1] as LessonBlock["kind"], title: m[2].trim(), body: body.join("\n"), n }, next: j + 1 };
}

export interface Figure {
  n: number;
  kind: "code" | "table" | "scene";
  /** Index of the "## " section the figure sits in (-1 before the first heading). */
  section: number;
  lang: string;
  /** The code, or the table's Markdown lines. */
  text: string;
}

/** Every fenced code block (or concept scene) and pipe table, in order, with the "## " section it belongs to. */
export function extractFigures(md: string): Figure[] {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const out: Figure[] = [];
  let section = -1;
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    const lessonBlock = readLessonBlock(lines, i, 0);
    if (lessonBlock) {
      i = lessonBlock.next;
      continue;
    }
    if (line.trim().startsWith("```")) {
      const lang = line.trim().slice(3).trim();
      const body: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) body.push(lines[i++]);
      i++;
      // A ```scene fence holds only a scene id; the guide view draws the scene it names.
      const isScene = lang === "scene";
      out.push({ n: out.length, kind: isScene ? "scene" : "code", section, lang, text: isScene ? body.join("\n").trim() : body.join("\n") });
      continue;
    }
    if (line.trim().startsWith("|") && lines[i + 1]?.trim().startsWith("|")) {
      const body: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) body.push(lines[i++]);
      out.push({ n: out.length, kind: "table", section, lang: "", text: body.join("\n") });
      continue;
    }
    if (line.startsWith("## ")) section++;
    i++;
  }
  return out;
}

/** The id a "## " heading gets with headingIds; the guide outline uses the same function. */
export function headingId(text: string): string {
  return `sec-${text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}`;
}

export function renderMarkdown(md: string, opts: MarkdownOptions = {}): React.ReactNode {
  if (!md.trim()) {
    return (
      <div className="mono" style={{ fontSize: 12, color: "var(--ink-muted)" }}>
        Nothing written yet. Start capturing trade-offs, latency math, or hop quotes...
      </div>
    );
  }

  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let figureN = 0;
  let lessonN = 0;

  while (i < lines.length) {
    const line = lines[i];

    const lessonBlock = readLessonBlock(lines, i, lessonN);
    if (lessonBlock) {
      lessonN++;
      const key = `lesson-${i}`;
      blocks.push(
        <React.Fragment key={key}>
          {opts.lesson ? opts.lesson(lessonBlock.block, key) : renderMarkdown(lessonBlock.block.body, { code: opts.code })}
        </React.Fragment>,
      );
      i = lessonBlock.next;
      continue;
    }

    // Fenced code block ```lang
    if (line.trim().startsWith("```")) {
      const lang = line.trim().slice(3).trim();
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      i++; // consume closing fence
      const asFigure = opts.figure?.(figureN++, `fig-${i}`);
      if (asFigure != null) {
        blocks.push(<React.Fragment key={`fig-${i}`}>{asFigure}</React.Fragment>);
        continue;
      }
      if (opts.code) {
        blocks.push(<React.Fragment key={`code-${i}`}>{opts.code(codeLines.join("\n"), lang, `code-${i}`)}</React.Fragment>);
        continue;
      }
      blocks.push(
        <div
          key={`code-${i}`}
          style={{
            margin: "8px 0",
            borderRadius: 7,
            border: "1px solid var(--border)",
            background: "var(--bg-subtle)",
            overflow: "hidden",
          }}
        >
          {lang && (
            <div
              className="mono"
              style={{
                fontSize: 9.5,
                padding: "3px 10px",
                borderBottom: "1px solid var(--border-soft)",
                color: "var(--accent)",
                textTransform: "uppercase",
              }}
            >
              {lang}
            </div>
          )}
          <pre
            className="mono"
            style={{
              margin: 0,
              padding: "9px 11px",
              fontSize: 11.5,
              lineHeight: 1.5,
              overflowX: "auto",
              whiteSpace: "pre-wrap",
            }}
          >
            {codeLines.join("\n")}
          </pre>
        </div>
      );
      continue;
    }

    // Headings
    if (line.startsWith("### ")) {
      blocks.push(
        <h4 key={`h3-${i}`} className="mono" style={{ margin: "12px 0 4px", fontSize: 13, color: "var(--accent)" }}>
          {renderInlineFormatting(line.slice(4))}
        </h4>
      );
      i++;
      continue;
    }
    if (line.startsWith("## ")) {
      blocks.push(
        <h3 key={`h2-${i}`} id={opts.headingIds ? headingId(line.slice(3)) : undefined} className="mono" style={{ margin: "14px 0 6px", fontSize: 14.5, color: "var(--ink-primary)" }}>
          {renderInlineFormatting(line.slice(3))}
        </h3>
      );
      i++;
      continue;
    }
    if (line.startsWith("# ")) {
      blocks.push(
        <h2
          key={`h1-${i}`}
          className="mono"
          style={{
            margin: "6px 0 8px",
            fontSize: 16.5,
            paddingBottom: 6,
            borderBottom: "1px solid var(--border-soft)",
          }}
        >
          {renderInlineFormatting(line.slice(2))}
        </h2>
      );
      i++;
      continue;
    }

    // Blockquote
    if (line.trim().startsWith("> ")) {
      blocks.push(
        <blockquote
          key={`bq-${i}`}
          style={{
            margin: "8px 0",
            padding: "6px 12px",
            borderLeft: "3px solid var(--accent)",
            background: "var(--accent-soft)",
            borderRadius: "0 6px 6px 0",
            fontSize: 12.5,
            lineHeight: 1.55,
            color: "var(--ink-primary)",
          }}
        >
          {renderInlineFormatting(line.trim().slice(2))}
        </blockquote>
      );
      i++;
      continue;
    }

    // Bullet list
    if (/^\s*[-*]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*]\s+/, ""));
        i++;
      }
      blocks.push(
        <ul key={`ul-${i}`} style={{ margin: "6px 0 8px 18px", padding: 0, fontSize: 13, lineHeight: 1.6 }}>
          {items.map((item, idx) => {
            // A checklist item from the note editor: "- [ ] text" or "- [x] text".
            const task = /^\[([ xX])\]\s+/.exec(item);
            return (
              <li key={idx} style={{ marginBottom: 3 }} data-task={task ? (task[1] === " " ? "open" : "done") : undefined}>
                {task && <span aria-hidden>{task[1] === " " ? "☐ " : "☑ "}</span>}
                {renderInlineFormatting(task ? item.slice(task[0].length) : item)}
              </li>
            );
          })}
        </ul>
      );
      continue;
    }

    // Simple Markdown pipe table
    if (line.trim().startsWith("|") && lines[i + 1]?.trim().startsWith("|")) {
      const tableLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        tableLines.push(lines[i]);
        i++;
      }
      const parseRow = (row: string) =>
        row
          .trim()
          .replace(/^\|/, "")
          .replace(/\|$/, "")
          .split("|")
          .map((c) => c.trim());
      const tableFigure = opts.figure?.(figureN++, `fig-${i}`);
      if (tableFigure != null) {
        blocks.push(<React.Fragment key={`fig-${i}`}>{tableFigure}</React.Fragment>);
        continue;
      }
      const headers = parseRow(tableLines[0]);
      const dataRows = tableLines.slice(2).map(parseRow);
      blocks.push(
        <table key={`tbl-${i}`} className="trace-table" style={{ margin: "8px 0", border: "1px solid var(--border-soft)" }}>
          <thead>
            <tr>
              {headers.map((h, hIdx) => (
                <th key={hIdx}>{renderInlineFormatting(h)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {dataRows.map((row, rIdx) => (
              <tr key={rIdx}>
                {row.map((cell, cIdx) => (
                  <td key={cIdx} style={{ fontFamily: "var(--font-sans)" }}>
                    {renderInlineFormatting(cell)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );
      continue;
    }

    if (!line.trim()) {
      i++;
      continue;
    }

    blocks.push(
      <p key={`p-${i}`} style={{ margin: "6px 0", fontSize: 13, lineHeight: 1.62, color: "var(--ink-secondary)" }}>
        {renderInlineFormatting(line)}
      </p>
    );
    i++;
  }

  return <div>{blocks}</div>;
}
