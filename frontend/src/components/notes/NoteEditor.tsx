import React, { useCallback, useEffect, useRef, useState } from "react";
import { EditorContent, useEditor, useEditorState, type Editor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Markdown } from "@tiptap/markdown";
import Highlight from "@tiptap/extension-highlight";
import Placeholder from "@tiptap/extension-placeholder";
import { TaskItem, TaskList } from "@tiptap/extension-list";
import { TableKit } from "@tiptap/extension-table";
import {
  Bold,
  Code,
  Highlighter,
  Heading,
  Italic,
  List,
  ListChecks,
  ListOrdered,
  SquareCode,
  Table2,
} from "lucide-react";

/**
 * The one note editor: looks like a page, saves as Markdown.
 * Typing **, -, ## or [ ] turns into formatting at once; "/" opens study templates.
 * The Markdown it hands back is the same format notes were stored in before, so old notes open unchanged.
 */

export interface NoteEditorProps {
  /** Markdown to show. Read once when the editor mounts or when `docKey` changes. */
  value: string;
  /** Called with the note as Markdown after every change. */
  onChange: (md: string) => void;
  /** Change this to load a different note into the same editor. */
  docKey: string;
  placeholder?: string;
  autoFocus?: boolean;
  /** Shorter toolbar and padding for drawers and dialogs. */
  compact?: boolean;
  ariaLabel?: string;
  /** Filled with a handle for adding text from outside, such as a quote from the page. */
  handleRef?: React.MutableRefObject<NoteEditorHandle | null>;
}

export interface NoteEditorHandle {
  /** Add Markdown at the end of the note, as its own paragraph. */
  append: (markdown: string) => void;
  focus: () => void;
}

interface SlashItem {
  id: string;
  label: string;
  hint: string;
  run: (e: Editor) => void;
}

/** Insert a Markdown template and put the cursor at the end of its first line, where you start typing. */
const md = (e: Editor, text: string) => {
  const start = e.state.selection.from;
  e.chain().focus().insertContent(text, { contentType: "markdown" }).run();
  let at: number | null = null;
  e.state.doc.nodesBetween(Math.max(0, start - 1), e.state.doc.content.size, (node, pos) => {
    if (at !== null) return false;
    if (node.isTextblock && pos + node.nodeSize > start - 1) {
      at = pos + node.nodeSize - 1;
      return false;
    }
    return true;
  });
  if (at !== null) e.commands.setTextSelection(at);
};

export const SLASH_ITEMS: SlashItem[] = [
  { id: "cue", label: "Pattern cue", hint: "When I see X, I reach for Y", run: (e) => md(e, "**When I see:** \n\n**I reach for:** ") },
  { id: "tradeoff", label: "Trade-off", hint: "Chose A over B because…", run: (e) => md(e, "**Chose:** \n\n**Over:** \n\n**Because:** ") },
  { id: "bug", label: "Bug I made", hint: "What went wrong and the fix", run: (e) => md(e, "**Bug I made:** \n\n**Fix:** ") },
  { id: "recall", label: "Recall question", hint: "A question to test yourself later", run: (e) => md(e, "**Q:** \n\n**A:** ") },
  { id: "todo", label: "Checklist", hint: "Things to do or revisit", run: (e) => e.chain().focus().toggleTaskList().run() },
  { id: "heading", label: "Heading", hint: "A section title", run: (e) => e.chain().focus().toggleHeading({ level: 2 }).run() },
  { id: "table", label: "Table", hint: "Compare options side by side", run: (e) => e.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run() },
  { id: "code", label: "Code", hint: "A code block", run: (e) => e.chain().focus().toggleCodeBlock().run() },
];

/** The "/word" typed at the start of the current line, with where it starts. */
function slashQuery(e: Editor): { from: number; query: string } | null {
  const { $from, empty } = e.state.selection;
  if (!empty || $from.parent.type.name === "codeBlock") return null;
  const before = $from.parent.textBetween(0, $from.parentOffset, "\n", "\n");
  const m = /(?:^|\s)\/([a-z-]*)$/i.exec(before);
  if (!m) return null;
  return { from: $from.pos - m[1].length - 1, query: m[1].toLowerCase() };
}

export const NoteEditor: React.FC<NoteEditorProps> = ({
  value,
  onChange,
  docKey,
  placeholder = "Write here, or type / for a template",
  autoFocus,
  compact,
  ariaLabel = "Note",
  handleRef,
}) => {
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;
  const [slash, setSlash] = useState<{ from: number; query: string; top?: number; bottom?: number; left: number } | null>(null);
  const [active, setActive] = useState(0);
  const wrapRef = useRef<HTMLDivElement>(null);

  const editor = useEditor({
    extensions: [
      StarterKit.configure({ underline: false, heading: { levels: [2, 3] }, link: { openOnClick: false, autolink: true } }),
      Markdown,
      Highlight,
      TaskList,
      TaskItem.configure({ nested: true }),
      TableKit.configure({ table: { resizable: false } }),
      Placeholder.configure({ placeholder }),
    ],
    content: value,
    contentType: "markdown",
    autofocus: autoFocus ? "end" : false,
    editorProps: { attributes: { "aria-label": ariaLabel, "aria-multiline": "true", role: "textbox", class: "note-prose" } },
    onUpdate: ({ editor: e }) => onChangeRef.current(e.getMarkdown()),
    immediatelyRender: true,
    shouldRerenderOnTransaction: false,
  });

  useEffect(() => {
    if (!handleRef || !editor) return;
    handleRef.current = {
      append: (markdown) =>
        editor.chain().focus("end").insertContentAt(editor.state.doc.content.size, markdown, { contentType: "markdown" }).run(),
      focus: () => editor.commands.focus("end"),
    };
    return () => {
      handleRef.current = null;
    };
  }, [editor, handleRef]);

  // Load another note into the same editor without firing onChange.
  const loadedKey = useRef(docKey);
  useEffect(() => {
    if (!editor || loadedKey.current === docKey) return;
    loadedKey.current = docKey;
    editor.commands.setContent(value, { contentType: "markdown", emitUpdate: false });
    setSlash(null);
    if (autoFocus) editor.commands.focus("end");
  }, [editor, docKey, value, autoFocus]);

  // Slash menu: open while the line ends in "/word".
  useEffect(() => {
    if (!editor) return;
    const update = () => {
      const q = slashQuery(editor);
      if (!q || !wrapRef.current) return setSlash(null);
      const c = editor.view.coordsAtPos(editor.state.selection.from);
      const box = wrapRef.current.getBoundingClientRect();
      setSlash((prev) => {
        if (prev?.query !== q.query) setActive(0);
        // Open below the line, or above it when the editor has no room left underneath.
        const below = box.bottom - c.bottom > 280;
        const left = Math.min(c.left - box.left, box.width - 250);
        return below ? { ...q, top: c.bottom - box.top + 4, left } : { ...q, bottom: box.bottom - c.top + 4, left };
      });
    };
    editor.on("transaction", update);
    editor.on("blur", () => setSlash(null));
    return () => {
      editor.off("transaction", update);
    };
  }, [editor]);

  const matches = slash ? SLASH_ITEMS.filter((s) => !slash.query || s.label.toLowerCase().includes(slash.query) || s.id.includes(slash.query)) : [];

  const choose = useCallback(
    (item: SlashItem) => {
      if (!editor || !slash) return;
      editor.chain().focus().deleteRange({ from: slash.from, to: editor.state.selection.from }).run();
      item.run(editor);
      setSlash(null);
    },
    [editor, slash],
  );

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (!slash || matches.length === 0) return;
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => (a + 1) % matches.length); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => (a - 1 + matches.length) % matches.length); }
    else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); choose(matches[Math.min(active, matches.length - 1)]); }
    else if (e.key === "Escape") { e.preventDefault(); setSlash(null); }
  };

  const state = useEditorState({
    editor,
    selector: ({ editor: e }) =>
      e
        ? {
            bold: e.isActive("bold"),
            italic: e.isActive("italic"),
            highlight: e.isActive("highlight"),
            heading: e.isActive("heading"),
            bullet: e.isActive("bulletList"),
            ordered: e.isActive("orderedList"),
            task: e.isActive("taskList"),
            code: e.isActive("code"),
            codeBlock: e.isActive("codeBlock"),
            table: e.isActive("table"),
          }
        : null,
  });

  if (!editor) return null;
  const c = () => editor.chain().focus();
  const tools: { key: string; label: string; icon: typeof Bold; on?: boolean; run: () => void }[] = [
    { key: "b", label: "Bold (Ctrl+B)", icon: Bold, on: state?.bold, run: () => c().toggleBold().run() },
    { key: "i", label: "Italic (Ctrl+I)", icon: Italic, on: state?.italic, run: () => c().toggleItalic().run() },
    { key: "hl", label: "Highlight", icon: Highlighter, on: state?.highlight, run: () => c().toggleHighlight().run() },
    { key: "h", label: "Heading", icon: Heading, on: state?.heading, run: () => c().toggleHeading({ level: 2 }).run() },
    { key: "ul", label: "Bullet list", icon: List, on: state?.bullet, run: () => c().toggleBulletList().run() },
    { key: "ol", label: "Numbered list", icon: ListOrdered, on: state?.ordered, run: () => c().toggleOrderedList().run() },
    { key: "task", label: "Checklist", icon: ListChecks, on: state?.task, run: () => c().toggleTaskList().run() },
    { key: "code", label: "Inline code", icon: Code, on: state?.code, run: () => c().toggleCode().run() },
    { key: "cb", label: "Code block", icon: SquareCode, on: state?.codeBlock, run: () => c().toggleCodeBlock().run() },
    { key: "t", label: "Table", icon: Table2, on: state?.table, run: () => c().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run() },
  ];

  return (
    <div className={`note-editor${compact ? " compact" : ""}`} ref={wrapRef} onKeyDownCapture={onKeyDown}>
      <div className="note-tools" role="toolbar" aria-label="Formatting">
        {tools.map((t) => (
          <button
            key={t.key}
            type="button"
            className="note-tool"
            aria-label={t.label}
            title={t.label}
            aria-pressed={Boolean(t.on)}
            onMouseDown={(e) => e.preventDefault()}
            onClick={t.run}
          >
            <t.icon size={15} aria-hidden />
          </button>
        ))}
        {state?.table && (
          <span className="note-table-tools">
            <button type="button" className="note-tool text" onMouseDown={(e) => e.preventDefault()} onClick={() => c().addRowAfter().run()}>+ row</button>
            <button type="button" className="note-tool text" onMouseDown={(e) => e.preventDefault()} onClick={() => c().addColumnAfter().run()}>+ column</button>
            <button type="button" className="note-tool text" onMouseDown={(e) => e.preventDefault()} onClick={() => c().deleteTable().run()}>Remove table</button>
          </span>
        )}
      </div>
      <EditorContent editor={editor} className="note-body" />
      {slash && matches.length > 0 && (
        <div className="note-slash" role="listbox" aria-label="Insert" style={{ top: slash.top, bottom: slash.bottom, left: Math.max(0, slash.left) }}>
          {matches.map((m, i) => (
            <div
              key={m.id}
              role="option"
              aria-selected={i === active}
              className="note-slash-item"
              onMouseDown={(e) => {
                e.preventDefault();
                choose(m);
              }}
              onMouseEnter={() => setActive(i)}
            >
              <span>{m.label}</span>
              <small>{m.hint}</small>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default NoteEditor;
