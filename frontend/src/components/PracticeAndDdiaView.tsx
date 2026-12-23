import { levelLabel } from "../copy";
import React, { useEffect, useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { api, type FlashcardWithSm2, type QuizAnswerResult, type QuizWithAttempt } from "../api/client";
import type { PatternPlaybook } from "../types/hld";
import { humanizeKey, renderInlineCode } from "../utils/format";
import { lowerFirst } from "./PrepParts";
import { ReportIssueButton } from "./ReportIssueButton";
import { RATINGS, type BankSection } from "./ReviewView";

interface PracticeAndDdiaViewProps {
  section: BankSection;
  topicFilter: string | null;
  patterns: PatternPlaybook[];
  foundations: any;
  topicMetaById: Record<string, { title: string; ready: boolean }>;
  onPracticeUpdated: () => void;
  onOpenTopic: (topicId: string) => void;
}

/** The full bank behind Review: every card and question, and the short notes they come from. */
export const PracticeAndDdiaView: React.FC<PracticeAndDdiaViewProps> = ({
  section,
  topicFilter,
  patterns,
  foundations,
  topicMetaById,
  onPracticeUpdated,
  onOpenTopic,
}) => {
  const [cards, setCards] = useState<FlashcardWithSm2[]>([]);
  const [cardIdx, setCardIdx] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [dueOnly, setDueOnly] = useState(false);

  const [quizzes, setQuizzes] = useState<QuizWithAttempt[]>([]);
  const [quizFeedback, setQuizFeedback] = useState<Record<string, QuizAnswerResult>>({});

  const loadPractice = async () => {
    const [fcRes, qRes] = await Promise.all([
      api.getFlashcards({ topicId: topicFilter ?? undefined, dueOnly }),
      api.getQuizzes(topicFilter ?? undefined),
    ]);
    setCards(fcRes.flashcards);
    setCardIdx(0);
    setFlipped(false);
    setQuizzes(qRes.quizzes);
  };

  useEffect(() => {
    loadPractice();
  }, [topicFilter, dueOnly]);

  const activeCard = cards[cardIdx] ?? null;

  const handleRateCard = async (rating: "again" | "hard" | "good" | "easy") => {
    if (!activeCard) return;
    await api.reviewFlashcard(activeCard.id, rating);
    onPracticeUpdated();
    setFlipped(false);
    if (cardIdx < cards.length - 1) {
      setCardIdx((i) => i + 1);
    } else {
      await loadPractice();
    }
  };

  const handleAnswerQuiz = async (qId: string, optionIdx: number) => {
    const res = await api.answerQuiz(qId, optionIdx);
    setQuizFeedback((prev) => ({ ...prev, [qId]: res }));
    onPracticeUpdated();
  };

  const about = (topicId: string, difficulty: string) => `${topicMetaById[topicId]?.title ?? humanizeKey(topicId)}, ${levelLabel(difficulty).toLowerCase()}`;

  if (section === "cards")
    return (
      <div className="review-session">
        <div className="review-progress">
          <span className="review-progress-text">{cards.length === 0 ? "No cards" : `Card ${cardIdx + 1} of ${cards.length}`}</span>
          <label className="bank-due">
            <input name="dueOnly" type="checkbox" checked={dueOnly} onChange={(e) => setDueOnly(e.target.checked)} /> Due cards only
          </label>
        </div>
        {!activeCard ? (
          <p className="day-note">All caught up. Untick "Due cards only" to go through every card.</p>
        ) : (
          <div className="next-up review-card">
            <div className="review-card-meta">
              <span className="review-card-chapter">{about(activeCard.topicId, activeCard.difficulty)}</span>
              <span>{activeCard.sm2.intervalDays > 0 ? `Back in ${activeCard.sm2.intervalDays} day${activeCard.sm2.intervalDays === 1 ? "" : "s"}` : "New card"}</span>
              <ReportIssueButton topicId={activeCard.topicId} blockId={`flashcard:${activeCard.id}`} blockLabel={`Flashcard ${activeCard.id}`} />
            </div>
            <h2 className="review-prompt">{renderInlineCode(activeCard.front)}</h2>
            {flipped ? (
              <>
                <div className="review-back">{renderInlineCode(activeCard.back)}</div>
                <div className="review-rate">
                  <span className="review-rate-q">How well did you remember it?</span>
                  <div className="review-rate-btns">
                    {RATINGS.map((r) => (
                      <button key={r.id} className="review-rate-btn" data-rating={r.id} onClick={() => handleRateCard(r.id)}>
                        <b>{r.label}</b>
                      </button>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="review-recall">
                <button className="btn-primary" onClick={() => setFlipped(true)}>
                  Show the answer
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    );

  if (section === "checks")
    return (
      <ol className="bank-checks">
        {quizzes.map((q, n) => {
          const fb = quizFeedback[q.id];
          return (
            <li key={q.id}>
              <div className="review-card-meta">
                <span className="review-card-chapter">
                  Question {n + 1}. {about(q.topicId, q.difficulty)}
                </span>
                {q.lastAttempt && !fb && <span>{q.lastAttempt.isCorrect ? "Right last time" : "Wrong last time"}</span>}
                <ReportIssueButton topicId={q.topicId} blockId={`quiz:${q.id}`} blockLabel={`Quiz ${q.id}`} />
              </div>
              <p className="bank-scenario">{renderInlineCode(q.scenario)}</p>
              <h2 className="review-prompt">{renderInlineCode(q.question)}</h2>
              <div className="review-options" role="group" aria-label="Answers">
                {q.options.map((opt, i) => {
                  const state = !fb ? undefined : i === fb.correctIndex ? "right" : i === fb.selectedIndex ? "wrong" : "other";
                  const why = fb?.optionExplanations[i];
                  return (
                    <button key={i} className="review-option" data-state={state} onClick={() => handleAnswerQuiz(q.id, i)}>
                      <span>
                        {renderInlineCode(opt)}
                        {why && <small>{renderInlineCode(why)}</small>}
                      </span>
                      {state === "right" && <CheckCircle2 size={16} aria-label="correct answer" />}
                      {state === "wrong" && <XCircle size={16} aria-label="your answer" />}
                    </button>
                  );
                })}
              </div>
              {fb && (
                <p className="review-feedback" data-ok={fb.isCorrect} role="status">
                  <b>{fb.isCorrect ? "Right." : "Not quite."}</b> {renderInlineCode(fb.explanation)}
                </p>
              )}
            </li>
          );
        })}
      </ol>
    );

  if (section === "reading")
    return !foundations ? null : (
      <>
        <section className="lesson-group">
          <h2 className="day-h2">Designing Data-Intensive Applications, chapter by chapter</h2>
          <ul className="lesson-rows bank-notes">
            {foundations.ddiaChapterMap.map((ch: any) => {
              const ready = ch.linkedTopicIds.filter((t: string) => topicMetaById[t]?.ready);
              return (
                <li key={ch.chapter}>
                  <h3>
                    {ch.chapter}. {ch.title}
                  </h3>
                  <ul>
                    {ch.coreMentalModels.map((m: string) => (
                      <li key={m}>{m}</li>
                    ))}
                  </ul>
                  {ready.length > 0 && (
                    <p>
                      Lessons:{" "}
                      {ready.map((t: string, n: number) => (
                        <React.Fragment key={t}>
                          {n > 0 && ", "}
                          <button className="link-btn" onClick={() => onOpenTopic(t)}>
                            {topicMetaById[t]?.title}
                          </button>
                        </React.Fragment>
                      ))}
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
        <section className="lesson-group">
          <h2 className="day-h2">Principles from The Pragmatic Programmer</h2>
          <ul className="lesson-rows bank-notes">
            {foundations.pragmaticPrinciples.map((p: any) => (
              <li key={p.id}>
                <h3>{p.name}</h3>
                <p>{p.coreIdea}</p>
                <p>In system design: {lowerFirst(p.hldApplication)}</p>
                <p>In class design: {lowerFirst(p.lldApplication)}</p>
              </li>
            ))}
          </ul>
        </section>
      </>
    );

  return (
    <ul className="lesson-rows bank-notes">
      {patterns.map((p) => (
        <li key={p.id}>
          <h2>{p.name}</h2>
          <p>{p.summary}</p>
          <dl>
            <dt>Use it when</dt>
            <dd>{p.triggerSignals.join(", ")}</dd>
            <dt>Built from</dt>
            <dd>{p.coreComponents.join(", ")}</dd>
            <dt>Watch out for</dt>
            <dd>{p.commonPitfalls.join(", ")}</dd>
          </dl>
        </li>
      ))}
    </ul>
  );
};
