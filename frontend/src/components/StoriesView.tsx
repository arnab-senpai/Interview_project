import React, { useEffect, useRef, useState } from "react";
import { prepApi, type StoryBank } from "../api/prep";
import { SaveNote, useAutosave } from "./AnswerPad";
import { PageHead } from "./PrepParts";

const COMPANY = { amazon: "Amazon", atlassian: "Atlassian" } as const;

/** The story bank: eight kinds of story, each written through five short prompts and saved in Notes. */
export const StoriesView: React.FC<{ onBack: () => void; onOpenGuide: (id: string) => void; onOpenMock: (id: string) => void }> = ({ onBack, onOpenGuide, onOpenMock }) => {
  const [bank, setBank] = useState<StoryBank | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    prepApi.stories().then(
      (b) => {
        setBank(b);
        setOpen((b.stories.find((s) => s.started && !s.ready) ?? b.stories.find((s) => !s.started) ?? b.stories[0]).id);
      },
      (e) => setError((e as Error).message),
    );
  }, []);

  if (!bank) return <div className="learn-home plan-page">{error ? <p className="prep-error">{error}</p> : <div className="learn-loading">Loading…</div>}</div>;

  const story = bank.stories.find((s) => s.id === open)!;
  const written = (id: string, answers: Record<string, string>) => {
    const stories = bank.stories.map((s) => {
      if (s.id !== id) return s;
      const filled = bank.prompts.filter((p) => answers[p.id]?.trim()).length;
      return { ...s, answers, started: filled > 0, ready: filled === bank.prompts.length };
    });
    setBank({ ...bank, stories, ready: stories.filter((s) => s.ready).length });
  };

  return (
    <div className="learn-home plan-page task-page">
      <article className="guide-article mock stories">
        <PageHead title="Your story bank" facts={`${bank.ready} of ${bank.target} stories ready.`} onBack={onBack}>
          Six good stories answer most questions about how you work. Write each one in short notes, not sentences to learn by heart, then say it out loud in two
          minutes. New to this?{" "}
          <button className="link-btn" onClick={() => onOpenGuide("behavioral-stories")}>
            Read the lesson first
          </button>
          .
        </PageHead>
        <div className="story-split">
        <div className="check-tabs story-list" role="tablist" aria-label="Stories">
          {bank.stories.map((s) => (
            <button key={s.id} role="tab" aria-selected={s.id === open} onClick={() => setOpen(s.id)}>
              {s.title}
              <small>{s.ready ? "Ready" : s.started ? "Started" : ""}</small>
            </button>
          ))}
        </div>
        <StoryForm key={story.id} story={story} prompts={bank.prompts} onChange={(a) => written(story.id, a)} />
        </div>
        {bank.ready >= bank.target && (
          <p className="guide-tip">
            You have {bank.ready} stories ready. Try them on a person:{" "}
            <button className="link-btn" onClick={() => onOpenMock("mock-behavioral")}>
              open the behavioural mock
            </button>
            .
          </p>
        )}
      </article>
    </div>
  );
};

function StoryForm({ story, prompts, onChange }: { story: StoryBank["stories"][number]; prompts: StoryBank["prompts"]; onChange: (a: Record<string, string>) => void }) {
  const answers = useRef(story.answers);
  const { state, push } = useAutosave((a: Record<string, string>) => prepApi.saveStory(story.id, a));
  const change = (id: string, text: string) => {
    answers.current = { ...answers.current, [id]: text };
    onChange(answers.current);
    push(answers.current);
  };
  return (
    <section className="mock-round" role="tabpanel">
      <div className="mock-round-head">
        <h2>{story.title}</h2>
        <SaveNote state={state} />
      </div>
      <p className="mock-look">{story.find}</p>
      <div className="story-meta">
        <div>
          <div className="writeup-col-head">They ask</div>
          <ul>
            {story.asked.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </div>
        <div>
          <div className="writeup-col-head">It can show</div>
          <ul>
            {(Object.keys(COMPANY) as Array<keyof typeof COMPANY>).map((c) => (
              <li key={c}>
                {COMPANY[c]}: {story.values[c]?.join(", ")}
              </li>
            ))}
          </ul>
        </div>
      </div>
      {prompts.map((p) => (
        <section key={p.id} className="writeup-part">
          <label htmlFor={`story-${p.id}`} className="writeup-part-title">
            {p.label}
          </label>
          <p className="writeup-ask">{p.ask}</p>
          <textarea id={`story-${p.id}`} className="writeup-text" rows={p.id === "action" ? 7 : 3} value={story.answers[p.id] ?? ""} onChange={(e) => change(p.id, e.target.value)} spellCheck />
        </section>
      ))}
    </section>
  );
}
