import { CircleCheck } from "lucide-react";
import type { Question } from "../../api/interactive";
import { renderInline } from "../../utils/markdown";

/** A question without a score: each pick shows why, and you can pick again. */
export function Choices({ question, picked, onPick }: { question: Question; picked: number | null; onPick: (i: number) => void }) {
  return (
    <div className="il-ask">
      <p className="lab-q">{renderInline(question.question)}</p>
      {question.options.map((o, i) => (
        <div key={o.text} className="lab-option-wrap">
          <button className="lab-option" aria-pressed={picked === i} data-state={picked === i ? (o.correct ? "right" : "near") : undefined} onClick={() => onPick(i)}>
            {picked === i && o.correct ? <CircleCheck size={15} aria-label="right" /> : <span className="lab-radio" aria-hidden />}
            <span>{renderInline(o.text)}</span>
          </button>
          {picked === i && <p className="lab-why">{renderInline(o.why)}</p>}
        </div>
      ))}
    </div>
  );
}
