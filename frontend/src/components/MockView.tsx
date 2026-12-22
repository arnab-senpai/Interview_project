import React, { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Clock, Copy, Users } from "lucide-react";
import { prepApi, type MockOverview, type MockRound, type MockRun, type WrittenAnswer } from "../api/prep";
import { AnswerPad, SaveNote, useAutosave } from "./AnswerPad";
import { FollowUps, SampleAnswer } from "./FollowUps";
import { KIND_LABEL, RoundBrief, RoundClock, RubricScorer, levelText } from "./MockParts";

interface MockViewProps {
  mockId: string;
  onBack: () => void;
}

/** A mock interview: rounds on their own clocks, self-scored on a rubric, with a link a colleague can score from. */
export const MockView: React.FC<MockViewProps> = ({ mockId, onBack }) => {
  const [overview, setOverview] = useState<MockOverview | null>(null);
  const [run, setRun] = useState<MockRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    try {
      const o = await prepApi.mock(mockId);
      setOverview(o);
      const open = o.runs.find((r) => !r.finished) ?? o.runs[0];
      if (open) setRun(await prepApi.mockRun(open.id));
    } catch (e) {
      setError((e as Error).message);
    }
  }, [mockId]);

  useEffect(() => {
    void load();
  }, [load]);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!overview) return <div className="learn-home"><div className="learn-loading">Loading…</div></div>;

  const start = async () => {
    try {
      setRun(await prepApi.startMock(mockId));
      setOverview(await prepApi.mock(mockId));
    } catch (e) {
      setError((e as Error).message);
    }
  };
  const shareUrl = run?.shareToken ? `${window.location.origin}/mock-review/${run.shareToken}` : "";
  const total = overview.rounds.reduce((a, r) => a + r.minutes, 0);

  return (
    <div className="learn-home guide">
      <article className="guide-article mock">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <div className="learn-kicker">
          Week {overview.week} · Mock interview
          <span className="prep-dates">
            <Clock size={12} aria-hidden /> {total} min · {overview.rounds.map((r) => KIND_LABEL[r.kind].replace(" round", "")).join(", ")}
          </span>
        </div>
        <h1 className="guide-title">{overview.title}</h1>
        <p className="guide-summary">{overview.summary}</p>

        {!run ? (
          <section className="writeup-rules">
            <h2>How this works</h2>
            <ul>
              <li>Starting picks a medium LeetCode problem you have not attempted for each DSA round, without naming its pattern, and makes a share link.</li>
              <li>Run each round on its clock, ideally with a colleague as the interviewer. Send them the link: they see the questions and the rubric and can score you without an account.</li>
              <li>Write your answer under each question: code for the coding and class design rounds, six parts for a system design. It is saved as you type.</li>
              <li>Score yourself on every round too. When a colleague scores you, their scores are the ones that count toward readiness.</li>
            </ul>
            <button className="btn-primary" onClick={() => void start()}>Start this mock</button>
          </section>
        ) : (
          <>
            <section className="mock-share">
              <div className="mock-share-head">
                <Users size={15} aria-hidden /> Interviewer link
              </div>
              <p>Send this to the colleague running your mock. Anyone with the link can see the questions and what you wrote, and add scores, so share it only with them.</p>
              <div className="mock-share-row">
                <input readOnly value={shareUrl} onFocus={(e) => e.currentTarget.select()} aria-label="Interviewer link" />
                <button
                  className="btn-secondary"
                  onClick={() => {
                    void navigator.clipboard?.writeText(shareUrl).then(() => setCopied(true));
                  }}
                >
                  <Copy size={13} aria-hidden /> {copied ? "Copied" : "Copy"}
                </button>
              </div>
              <div className="mock-scoreline">
                <span>You: {levelText(run.score?.self)}</span>
                <span>{run.reviewer ?? "Interviewer"}: {levelText(run.score?.peer)}</span>
                {run.score?.confidence && <span className="prep-chip" data-on="true">Counts as {run.score.confidence}</span>}
              </div>
            </section>
            {run.rounds.map((r) => (
              <section key={r.id} className="mock-round">
                <div className="mock-round-head">
                  <h2>{KIND_LABEL[r.kind]}</h2>
                  <span className="writeup-min">{r.minutes} min</span>
                </div>
                <RoundBrief r={r} />
                <RoundWork key={run.id} runId={run.id!} r={r} />
                {r.peer && (
                  <div className="mock-peer">
                    <div className="writeup-col-head">{run.reviewer ?? "Interviewer"} scored</div>
                    <ul>
                      {r.rubric.map((d) => (
                        <li key={d.id}>
                          {d.label}: <strong>{r.peer!.scores[d.id]}</strong>
                        </li>
                      ))}
                    </ul>
                    {r.peer.note && <p className="mock-peer-note">{r.peer.note}</p>}
                  </div>
                )}
                <div className="writeup-col-head">Your score</div>
                <RubricScorer
                  r={r}
                  initial={r.self}
                  saveLabel="Save my score"
                  onSave={async (s) => {
                    setRun(await prepApi.scoreRound(run.id!, r.id, s));
                  }}
                />
                {r.guide ? (
                  <>
                    <FollowUps
                      items={r.guide.followUps}
                      title="The interviewer pushes back"
                      intro="Answer each one out loud in about two minutes, then open the answer. In a real round these questions often decide the score."
                    />
                    <SampleAnswer guide={r.guide} parts={r.parts} />
                  </>
                ) : (
                  <p className="today-note">{r.kind === "dsa" ? "Follow-up questions and the pattern's name" : "Follow-up questions and a sample answer"} open here once you have scored the round.</p>
                )}
              </section>
            ))}
            {overview.runs.length > 0 && (
              <section className="writeup-past">
                <h2>Runs of this mock</h2>
                <ul>
                  {overview.runs.map((x) => (
                    <li key={x.id}>
                      <button className="link-btn" onClick={() => void prepApi.mockRun(x.id).then(setRun)}>
                        {x.startedOn}
                      </button>
                      <span>{x.finished ? "finished" : "in progress"}</span>
                      <span>You {levelText(x.score.self)} · interviewer {levelText(x.score.peer)}</span>
                    </li>
                  ))}
                </ul>
                {run.finished && (
                  <button className="link-btn" onClick={() => void start()}>
                    Run it again with new problems
                  </button>
                )}
              </section>
            )}
          </>
        )}
      </article>
    </div>
  );
};

/** One round's clock and answer, saved together. */
function RoundWork({ runId, r }: { runId: string; r: MockRound }) {
  const [answer, setAnswer] = useState<WrittenAnswer>(r.answer ?? { seconds: 0 });
  const latest = useRef(answer);
  const { state, push } = useAutosave((v: WrittenAnswer) => prepApi.saveMockAnswer(runId, r.id, v));
  const change = (v: WrittenAnswer) => {
    latest.current = v;
    setAnswer(v);
    push(v);
  };
  return (
    <>
      <RoundClock minutes={r.minutes} used={r.answer?.seconds ?? 0} onUsed={(seconds) => change({ ...latest.current, seconds })} />
      <div className="answer-head">
        <span className="writeup-col-head">{r.kind === "dsa" ? "Your code (submit it on LeetCode too)" : r.kind === "lld" ? "Your classes and code" : r.kind === "behavioral" ? "Notes: the points you made, and what they asked next" : "Your design"}</span>
        <SaveNote state={state} />
      </div>
      <AnswerPad
        id={`${runId}-${r.id}`}
        prose={r.kind === "behavioral"}
        parts={r.parts}
        value={answer}
        // The clock may have moved on since this box was drawn, so its latest time wins.
        onChange={(v) => change({ ...v, seconds: latest.current.seconds })}
        label={`Your answer to the ${KIND_LABEL[r.kind]}`}
      />
    </>
  );
}
