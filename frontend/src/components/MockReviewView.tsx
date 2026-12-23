import React, { useEffect, useState } from "react";
import { prepApi, type MockRun } from "../api/prep";
import { AnswerRead } from "./AnswerPad";
import { InterviewerGuide } from "./FollowUps";
import { KIND_LABEL, RoundBrief, RoundClock, RubricScorer } from "./MockParts";

const NAME_KEY = "systemcraft.reviewerName";

/** The page a colleague opens from a mock's share link: no account, just the questions and the rubric. */
export const MockReviewView: React.FC<{ token: string }> = ({ token }) => {
  const [run, setRun] = useState<MockRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState(() => localStorage.getItem(NAME_KEY) ?? "");

  useEffect(() => {
    prepApi.review(token).then(setRun, (e) => setError((e as Error).message));
  }, [token]);

  return (
    <div className="mock-review-page">
      <header className="mock-review-bar">
        <strong>SystemCraft</strong> <span>Mock interview scoring</span>
      </header>
      <main className="learn-home plan-page task-page">
        <article className="guide-article mock">
          {error && <p className="prep-error">{error}</p>}
          {!run && !error && <div className="learn-loading">Loading…</div>}
          {run && (
            <>
              <h1 className="page-title">{run.title}</h1>
              <p className="guide-facts">You are interviewing {run.learner}.</p>
              <p className="page-sub">
                Thank you for running this. Give each round its time, ask follow-ups as you would in a real loop, then score
                each dimension from 1 (strong no) to 4 (strong yes). Your scores count over their own.
              </p>
              <label className="mock-note mock-name">
                <span>Your name</span>
                <input
                  value={name}
                  maxLength={80}
                  onChange={(e) => {
                    setName(e.target.value);
                    localStorage.setItem(NAME_KEY, e.target.value);
                  }}
                />
              </label>
              {run.rounds.map((r) => (
                <section key={r.id} className="mock-round">
                  <div className="mock-round-head">
                    <h2>{KIND_LABEL[r.kind]}</h2>
                    <span className="writeup-min">{r.minutes} min</span>
                  </div>
                  <RoundBrief r={r} />
                  {r.guide && <InterviewerGuide guide={r.guide} parts={r.parts} />}
                  <RoundClock minutes={r.minutes} />
                  <div className="answer-head">
                    <span className="writeup-col-head">What {run.learner} wrote</span>
                    <button className="link-btn" onClick={() => void prepApi.review(token).then(setRun, (e) => setError((e as Error).message))}>
                      Refresh
                    </button>
                  </div>
                  <AnswerRead prose={r.kind === "behavioral"} answer={r.answer} parts={r.parts} />
                  <RubricScorer
                    r={r}
                    initial={r.peer}
                    saveLabel={name.trim() ? "Save scores" : "Add your name to save"}
                    onSave={async (s) => {
                      if (!name.trim()) throw new Error("Add your name first");
                      setRun(await prepApi.scoreAsReviewer(token, r.id, { ...s, reviewer: name.trim() }));
                    }}
                  />
                </section>
              ))}
            </>
          )}
        </article>
      </main>
    </div>
  );
};
