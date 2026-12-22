import type { AnswerPart, FollowUp, MockGuide } from "../api/prep";
import { renderMarkdown } from "../utils/markdown";
import CodeBlock from "./CodeBlock";

/** The interviewer's next questions. Each answer stays shut until the learner has given their own. */
export function FollowUps({ items, title, intro }: { items: FollowUp[]; title: string; intro: string }) {
  if (!items.length) return null;
  return (
    <section className="followups">
      <h2>{title}</h2>
      <p className="mock-look">{intro}</p>
      <ol>
        {items.map((f) => (
          <li key={f.ask}>
            <p className="followup-ask">{f.ask}</p>
            <details>
              <summary>What a strong answer says</summary>
              <p>{f.strong}</p>
            </details>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** A sample answer, one of several good ones, in the same shape as the learner's own. */
export function SampleAnswer({ guide, parts }: { guide: MockGuide; parts: AnswerPart[] | null }) {
  const s = guide.sample;
  if (!s) return null;
  return (
    <details className="sample-answer">
      <summary>One good answer, to compare with yours</summary>
      {s.parts
        ? (parts ?? []).map((p) => (
            <section key={p.id}>
              <h3>{p.title}</h3>
              <div className="guide-body">{renderMarkdown(s.parts![p.id])}</div>
            </section>
          ))
        : (
            <>
              <div className="guide-body">{renderMarkdown(s.overview ?? "")}</div>
              {s.code && <CodeBlock code={s.code} lang="python" />}
              {s.notes && <div className="guide-body">{renderMarkdown(s.notes)}</div>}
            </>
          )}
    </details>
  );
}

/** What the person running the round needs beside the question. */
export function InterviewerGuide({ guide, parts }: { guide: MockGuide; parts: AnswerPart[] | null }) {
  return (
    <details className="sample-answer">
      <summary>Interviewer's guide: hints, follow-up questions and what strong looks like</summary>
      <p className="mock-look">For you, not for the person you are interviewing. Give a hint only after they have been stuck for a few minutes, and note that you gave it.</p>
      <h3>Signs of a strong answer</h3>
      <ul>{guide.strong.map((x) => <li key={x}>{x}</li>)}</ul>
      <h3>Hints, in order</h3>
      <ul>{guide.hints.map((x) => <li key={x}>{x}</li>)}</ul>
      <h3>Follow-up questions</h3>
      <ul>
        {guide.followUps.map((f) => (
          <li key={f.ask}>
            <strong>{f.ask}</strong> {f.strong}
          </li>
        ))}
      </ul>
      <SampleAnswer guide={guide} parts={parts} />
    </details>
  );
}
