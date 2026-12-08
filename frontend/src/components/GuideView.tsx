import React, { useEffect, useState } from "react";
import { ArrowLeft, Clock } from "lucide-react";
import { prepApi, type PrepGuide } from "../api/prep";
import { renderMarkdown } from "../utils/markdown";

interface GuideViewProps {
  guideId: string;
  onBack: () => void;
  onOpenGuide: (id: string) => void;
}

const KIND_LABEL: Record<PrepGuide["kind"], string> = {
  primer: "Pattern primer",
  chapter: "Chapter",
  problem: "Problem",
  template: "Template",
};
const TRACK_LABEL: Record<PrepGuide["track"], string> = { dsa: "DSA", lld: "LLD", hld: "HLD" };

/** A primer, LLD chapter or LLD problem from content/prep/guides, read inside the plan. */
export const GuideView: React.FC<GuideViewProps> = ({ guideId, onBack, onOpenGuide }) => {
  const [guide, setGuide] = useState<PrepGuide | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    prepApi.guide(guideId).then(
      (g) => !cancelled && setGuide(g),
      (e) => !cancelled && setError((e as Error).message),
    );
    return () => {
      cancelled = true;
    };
  }, [guideId]);

  if (error) return <div className="learn-home"><p className="prep-error">{error}</p></div>;
  if (!guide) return <div className="learn-home"><div className="learn-loading">Loading…</div></div>;

  return (
    <div className="learn-home guide">
      <article className="guide-article">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back to the plan
        </button>
        <div className="learn-kicker">
          {TRACK_LABEL[guide.track]} · {KIND_LABEL[guide.kind]}
          <span className="prep-dates">
            <Clock size={12} aria-hidden /> {guide.minutes} min · {guide.language === "python" ? "Python" : "Java"}
          </span>
        </div>
        <h1 className="guide-title">{guide.title}</h1>
        <p className="guide-summary">{guide.summary}</p>
        {guide.language === "java" && guide.javaReason && <p className="prep-java-why">Why Java: {guide.javaReason}</p>}
        {guide.kind === "problem" && (
          <p className="guide-tip">
            Try it yourself first, with the{" "}
            <button className="link-btn" onClick={() => onOpenGuide("lld-problem-template")}>
              seven-step template
            </button>{" "}
            and a timer. Read the reference after.
          </p>
        )}
        <div className="guide-body">{renderMarkdown(guide.body)}</div>
        <footer className="guide-sources">
          <div className="guide-sources-head">Sources · checked {guide.lastVerified}</div>
          <ul>
            {guide.sources.map((s) => (
              <li key={s.title}>
                {s.url ? (
                  <a href={s.url} target="_blank" rel="noreferrer">
                    {s.title}
                  </a>
                ) : (
                  s.title
                )}
              </li>
            ))}
          </ul>
        </footer>
      </article>
    </div>
  );
};
