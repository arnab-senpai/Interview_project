import { useEffect, useRef } from "react";
import { defaultKeymap, history, historyKeymap, indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { HighlightStyle, bracketMatching, indentOnInput, syntaxHighlighting } from "@codemirror/language";
import { EditorState, StateEffect, StateField, type Extension } from "@codemirror/state";
import { Decoration, EditorView, drawSelection, highlightActiveLine, keymap, lineNumbers, type DecorationSet } from "@codemirror/view";
import { tags as t } from "@lezer/highlight";

/**
 * The exercise code editor: CodeMirror 6 with Python, coloured with the same --shiki-* tokens as the
 * guide's read-only code, so it follows the Warm Paper and Deep Focus Slate themes.
 */

const highlight = HighlightStyle.define([
  { tag: [t.keyword, t.controlKeyword, t.definitionKeyword, t.moduleKeyword, t.operatorKeyword], color: "var(--shiki-token-keyword)" },
  { tag: [t.string, t.special(t.string)], color: "var(--shiki-token-string)" },
  { tag: [t.number, t.bool, t.null, t.atom], color: "var(--shiki-token-constant)" },
  { tag: [t.comment, t.lineComment], color: "var(--shiki-token-comment)", fontStyle: "italic" },
  { tag: [t.function(t.variableName), t.function(t.propertyName), t.definition(t.function(t.variableName))], color: "var(--shiki-token-function)" },
  { tag: [t.className, t.definition(t.className), t.typeName], color: "var(--shiki-token-function)", fontWeight: "600" },
  { tag: [t.self, t.special(t.variableName)], color: "var(--shiki-token-parameter)" },
  { tag: [t.punctuation, t.bracket, t.operator], color: "var(--shiki-token-punctuation)" },
]);

const theme = EditorView.theme({
  "&": { fontSize: "13px", backgroundColor: "var(--bg-surface-solid)", color: "var(--ink-primary)" },
  "&.cm-focused": { outline: "none" },
  ".cm-scroller": { fontFamily: "var(--font-mono)", lineHeight: "1.6", fontVariantLigatures: "none" },
  ".cm-content": { padding: "8px 0", caretColor: "var(--accent)" },
  ".cm-gutters": { backgroundColor: "var(--bg-subtle)", color: "var(--ink-muted)", border: "none", borderRight: "1px solid var(--border-soft)" },
  ".cm-activeLine": { backgroundColor: "var(--bg-active-card)" },
  ".cm-activeLineGutter": { backgroundColor: "transparent", color: "var(--ink-primary)" },
  ".cm-cursor": { borderLeftColor: "var(--accent)", borderLeftWidth: "2px" },
  "&.cm-focused .cm-selectionBackground, .cm-selectionBackground": { backgroundColor: "var(--line-now) !important" },
  ".cm-error-line": { backgroundColor: "var(--danger-bg)", boxShadow: "inset 3px 0 0 var(--danger)" },
});

const setErrorLine = StateEffect.define<number | null>();
const errorLine = StateField.define<DecorationSet>({
  create: () => Decoration.none,
  update(deco, tr) {
    deco = deco.map(tr.changes);
    for (const e of tr.effects) {
      if (!e.is(setErrorLine)) continue;
      if (e.value == null || e.value < 1 || e.value > tr.state.doc.lines) return Decoration.none;
      const line = tr.state.doc.line(e.value);
      return Decoration.set([Decoration.line({ class: "cm-error-line" }).range(line.from)]);
    }
    return tr.docChanged ? Decoration.none : deco;
  },
  provide: (f) => EditorView.decorations.from(f),
});

export interface CodeEditorProps {
  value: string;
  onChange: (v: string) => void;
  /** Ctrl/Cmd+Enter */
  onRun?: () => void;
  /** Ctrl/Cmd+Shift+Enter */
  onSubmit?: () => void;
  /** 1-based line to mark as the error, or null. */
  errorLine?: number | null;
  label: string;
}

export default function CodeEditor({ value, onChange, onRun, onSubmit, errorLine: line, label }: CodeEditorProps) {
  const host = useRef<HTMLDivElement>(null);
  const view = useRef<EditorView | null>(null);
  const handlers = useRef({ onChange, onRun, onSubmit });
  handlers.current = { onChange, onRun, onSubmit };

  useEffect(() => {
    if (!host.current) return;
    const extensions: Extension[] = [
      lineNumbers(),
      history(),
      drawSelection(),
      indentOnInput(),
      bracketMatching(),
      highlightActiveLine(),
      EditorView.lineWrapping,
      python(),
      syntaxHighlighting(highlight),
      theme,
      errorLine,
      EditorState.tabSize.of(4),
      EditorView.contentAttributes.of({ "aria-label": label, tabindex: "0" }),
      keymap.of([
        { key: "Mod-Enter", run: () => (handlers.current.onRun?.(), true) },
        { key: "Mod-Shift-Enter", run: () => (handlers.current.onSubmit?.(), true) },
        indentWithTab,
        ...defaultKeymap,
        ...historyKeymap,
      ]),
      EditorView.updateListener.of((u) => {
        if (u.docChanged) handlers.current.onChange(u.state.doc.toString());
      }),
    ];
    view.current = new EditorView({ parent: host.current, state: EditorState.create({ doc: value, extensions }) });
    return () => {
      view.current?.destroy();
      view.current = null;
    };
    // The editor owns its text after it opens; outside changes come through the effect below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const v = view.current;
    if (v && v.state.doc.toString() !== value) {
      v.dispatch({ changes: { from: 0, to: v.state.doc.length, insert: value } });
    }
  }, [value]);

  useEffect(() => {
    view.current?.dispatch({ effects: setErrorLine.of(line ?? null) });
  }, [line]);

  return <div className="ex-editor" ref={host} />;
}
