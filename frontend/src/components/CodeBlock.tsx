import { useEffect, useState, type CSSProperties } from "react";
import { createCssVariablesTheme } from "shiki/core";
import { createHighlighterCore, createJavaScriptRegexEngine, useShikiHighlighter } from "react-shiki/core";

/**
 * Syntax-coloured code for guides. Loaded lazily, only on reading pages.
 * The theme is made of CSS variables (--shiki-*), set in index.css from the Warm Paper
 * and Deep Focus Slate tokens, so code follows the app theme with no second highlight pass.
 */
const theme = createCssVariablesTheme({ name: "systemcraft", variablePrefix: "--shiki-", fontStyle: true });

type Highlighter = Awaited<ReturnType<typeof createHighlighterCore>>;
let loading: Promise<Highlighter> | null = null;
function getHighlighter(): Promise<Highlighter> {
  loading ??= createHighlighterCore({
    themes: [theme],
    langs: [
      import("@shikijs/langs/python"),
      import("@shikijs/langs/java"),
      import("@shikijs/langs/sql"),
      import("@shikijs/langs/shellscript"),
      import("@shikijs/langs/json"),
      import("@shikijs/langs/yaml"),
    ],
    engine: createJavaScriptRegexEngine(),
  });
  return loading;
}

/** Each line knows its own indent, so a line too long for the box wraps under itself instead of being cut off. */
export const indentStyle = (line: string) => ({ "--indent": `${line.length - line.trimStart().length}ch` }) as CSSProperties;
const hangingIndent = {
  name: "hanging-indent",
  line(this: { source: string }, node: { properties: Record<string, unknown> }, n: number) {
    const line = this.source.split("\n")[n - 1] ?? "";
    node.properties.style = `--indent: ${line.length - line.trimStart().length}ch`;
  },
};

const ALIASES: Record<string, string> = { py: "python", sh: "shellscript", bash: "shellscript", shell: "shellscript", yml: "yaml" };
const KNOWN = new Set(["python", "java", "sql", "shellscript", "json", "yaml"]);

function Highlighted({ code, lang, highlighter }: { code: string; lang: string; highlighter: Highlighter }) {
  const out = useShikiHighlighter(code, lang, "systemcraft", { highlighter, transformers: [hangingIndent] });
  return <>{out ?? <pre className="sc-code-plain">{code}</pre>}</>;
}

export default function CodeBlock({ code, lang }: { code: string; lang: string }) {
  const [hl, setHl] = useState<Highlighter | null>(null);
  const name = ALIASES[lang.toLowerCase()] ?? lang.toLowerCase();
  const known = KNOWN.has(name);

  useEffect(() => {
    if (!known) return;
    let alive = true;
    getHighlighter().then((h) => alive && setHl(h), () => undefined);
    return () => {
      alive = false;
    };
  }, [known]);

  return (
    <div className="sc-code" data-wrap={known || undefined}>
      {known && hl ? <Highlighted code={code} lang={name} highlighter={hl} /> : <pre className="sc-code-plain" tabIndex={0}>{code}</pre>}
    </div>
  );
}
