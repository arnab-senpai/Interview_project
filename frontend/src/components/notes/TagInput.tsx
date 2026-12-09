import React, { useState } from "react";
import { X } from "lucide-react";

/** Tags as chips: Enter or comma adds one, Backspace on an empty box removes the last. */
export const TagInput: React.FC<{
  id: string;
  tags: string[];
  onChange: (tags: string[]) => void;
  suggestions?: string[];
}> = ({ id, tags, onChange, suggestions = [] }) => {
  const [draft, setDraft] = useState("");
  const add = (raw: string) => {
    const t = raw.trim().replace(/,$/, "").trim();
    if (t && !tags.some((x) => x.toLowerCase() === t.toLowerCase())) onChange([...tags, t]);
    setDraft("");
  };
  const listId = `${id}-suggest`;
  return (
    <div className="note-tags">
      {tags.map((t) => (
        <span key={t} className="note-tag">
          {t}
          <button type="button" aria-label={`Remove tag ${t}`} onClick={() => onChange(tags.filter((x) => x !== t))}>
            <X size={11} aria-hidden />
          </button>
        </span>
      ))}
      <input
        id={id}
        aria-label="Add a tag"
        list={suggestions.length ? listId : undefined}
        value={draft}
        placeholder={tags.length ? "Add tag" : "Add tags, like Sliding window or SOLID"}
        onChange={(e) => {
          const v = e.target.value;
          if (v.endsWith(",")) add(v);
          else setDraft(v);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            add(draft);
          } else if (e.key === "Backspace" && !draft && tags.length) {
            onChange(tags.slice(0, -1));
          }
        }}
        onBlur={() => draft && add(draft)}
      />
      {suggestions.length > 0 && (
        <datalist id={listId}>
          {suggestions.filter((s) => !tags.includes(s)).map((s) => (
            <option key={s} value={s} />
          ))}
        </datalist>
      )}
    </div>
  );
};
