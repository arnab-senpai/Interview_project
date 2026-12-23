import React, { useEffect, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { api, type TopicProgress } from "../api/client";
import type { HldCaseStudy } from "../types/hld";
import { humanizeKey, renderInlineCode } from "../utils/format";
import { ExplorerWorkspace } from "./ExplorerWorkspace";
import { NotesDrawer } from "./NotesDrawer";
import { levelLabel } from "../copy";
import { ReportIssueButton } from "./ReportIssueButton";

interface CaseStudiesViewProps {
  activeCaseId: string;
  onBack: () => void;
  onLoadPresetInEstimator: (preset: HldCaseStudy["estimationPreset"], title: string) => void;
  progressByTopic: Record<string, TopicProgress>;
  theme?: "light" | "dark";
  onNoteSaved?: () => void;
  onUpdateProgress: (
    topicId: string,
    payload: {
      kind: "lesson" | "case_study";
      status: "not_started" | "in_progress" | "completed";
      completedSteps: number[];
      activeLens: "intuition" | "mechanics" | "staffTradeoffs";
    }
  ) => void;
}

type Tab = "spec" | "topology" | "deepdives";
const TABS: { id: Tab; label: string }[] = [
  { id: "spec", label: "Requirements and APIs" },
  { id: "topology", label: "Follow a request" },
  { id: "deepdives", label: "Deep dives and score" },
];

/** An older worked example: what to build, the request drawn step by step, and a rubric to mark yourself. */
export const CaseStudiesView: React.FC<CaseStudiesViewProps> = ({
  activeCaseId,
  onBack,
  onLoadPresetInEstimator,
  progressByTopic,
  theme = "dark",
  onNoteSaved,
  onUpdateProgress,
}) => {
  const [error, setError] = useState<string | null>(null);
  const [caseStudy, setCaseStudy] = useState<HldCaseStudy | null>(null);
  const [tab, setTab] = useState<Tab>("spec");
  const [checkedCriteria, setCheckedCriteria] = useState<string[]>([]);
  const [notes, setNotes] = useState("");
  const [savingRubric, setSavingRubric] = useState(false);
  const [drawerNotesOpen, setDrawerNotesOpen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setCaseStudy(null);
    setError(null);
    api.getCaseStudy(activeCaseId).then(
      (cs) => !cancelled && setCaseStudy(cs),
      (e) => !cancelled && setError(String(e?.message ?? e)),
    );
    api.getRubric(activeCaseId).then(
      (r) => {
        if (cancelled) return;
        setCheckedCriteria(r.checkedCriteria ?? []);
        setNotes(r.notes ?? "");
      },
      () => undefined,
    );
    return () => {
      cancelled = true;
    };
  }, [activeCaseId]);

  const computedScore = React.useMemo(() => {
    if (!caseStudy) return 0;
    let total = 0;
    for (const sec of caseStudy.rubricChecklist) {
      const hit = sec.criteria.filter((c) => checkedCriteria.includes(c)).length;
      if (sec.criteria.length > 0) {
        total += Math.round((hit / sec.criteria.length) * sec.weight);
      }
    }
    return total;
  }, [caseStudy, checkedCriteria]);

  const handleToggleCriterion = async (criterion: string) => {
    if (!caseStudy) return;
    const next = checkedCriteria.includes(criterion)
      ? checkedCriteria.filter((c) => c !== criterion)
      : [...checkedCriteria, criterion];
    setCheckedCriteria(next);

    let nextScore = 0;
    for (const sec of caseStudy.rubricChecklist) {
      const hit = sec.criteria.filter((c) => next.includes(c)).length;
      if (sec.criteria.length > 0) nextScore += Math.round((hit / sec.criteria.length) * sec.weight);
    }

    setSavingRubric(true);
    try {
      await api.saveRubric(caseStudy.id, { checkedCriteria: next, notes, score: nextScore });
      onUpdateProgress(caseStudy.id, {
        kind: "case_study",
        status: nextScore >= 80 ? "completed" : "in_progress",
        completedSteps: [],
        activeLens: "mechanics",
      });
    } finally {
      setSavingRubric(false);
    }
  };

  const handleSaveNotes = async () => {
    if (!caseStudy) return;
    setSavingRubric(true);
    try {
      await api.saveRubric(caseStudy.id, { checkedCriteria, notes, score: computedScore });
    } finally {
      setSavingRubric(false);
    }
  };

  const back = (
    <button type="button" className="link-btn guide-back" onClick={onBack}>
      <ArrowLeft size={14} aria-hidden /> Timed designs
    </button>
  );
  if (error) {
    return (
      <div className="guide-scroll">
        {back}
        <p className="prep-error">Could not open this example: {error}</p>
      </div>
    );
  }
  if (!caseStudy) return <div className="guide-scroll learn-loading">Loading…</div>;

  const header = (
    <header className="guide-head">
      {back}
      <p className="guide-facts">
        Worked example, {levelLabel(caseStudy.levelTag).toLowerCase()}, about {caseStudy.estimatedMinutes} min
      </p>
      <h1 className="guide-title">{caseStudy.title}</h1>
      <p className="guide-summary">{caseStudy.subtitle}</p>
      <div className="guide-layers" role="group" aria-label="Parts of this example">
        {TABS.map((t) => (
          <button key={t.id} type="button" aria-pressed={tab === t.id} onClick={() => setTab(t.id)}>
            {t.label}
          </button>
        ))}
        <button type="button" onClick={() => setDrawerNotesOpen(true)}>
          Your notes
        </button>
      </div>
    </header>
  );
  const drawer = (
    <NotesDrawer open={drawerNotesOpen} topicId={caseStudy.id} topicTitle={caseStudy.title} onClose={() => setDrawerNotesOpen(false)} onNoteSaved={onNoteSaved} />
  );

  if (tab === "topology") {
    return (
      <div className="example-flow">
        {header}
        <ExplorerWorkspace
          lessonsIndex={[]}
          selectedLayer={null}
          activeLessonId={caseStudy.id}
          activeLesson={caseStudy.explorerTopology}
          loadingLesson={false}
          progressByTopic={progressByTopic}
          theme={theme}
          onSelectLesson={() => {}}
          onUpdateProgress={onUpdateProgress}
          onJumpToPractice={() => {}}
          standaloneMode={false}
        />
        {drawer}
      </div>
    );
  }

  return (
    <div className="guide-scroll">
      <article className="guide-article">
        {header}
        <div className="guide-body">
          {tab === "spec" ? (
            <div className="book-notes">
              <h2>What it has to do</h2>
              <ul>
                {caseStudy.functionalReqs.map((r) => (
                  <li key={r}>{renderInlineCode(r)}</li>
                ))}
              </ul>
              <h2>How well it has to do it</h2>
              <dl>
                {caseStudy.nonFunctionalReqs.map((n) => (
                  <div key={n.metric}>
                    <dt>{n.metric}</dt>
                    <dd>
                      <strong>{n.target}</strong>
                      <p>{renderInlineCode(n.rationale)}</p>
                    </dd>
                  </div>
                ))}
              </dl>
              <h2>The numbers, worked out</h2>
              <dl>
                {Object.entries(caseStudy.estimationPreset.workedSummary).map(([k, v]) => (
                  <div key={k}>
                    <dt>{humanizeKey(k)}</dt>
                    <dd>{renderInlineCode(v)}</dd>
                  </div>
                ))}
              </dl>
              <p>
                <button type="button" className="link-btn" onClick={() => onLoadPresetInEstimator(caseStudy.estimationPreset, caseStudy.title)}>
                  Change these numbers in the lesson Numbers that matter
                </button>
              </p>
              <h2>What it stores</h2>
              <dl>
                {caseStudy.coreEntities.map((ent) => (
                  <div key={ent.name}>
                    <dt>{ent.name}</dt>
                    <dd>
                      {ent.storageEngine}
                      <p>
                        Split by <code>{ent.partitionKey}</code>. Fields: {ent.keyFields.join(", ")}.
                      </p>
                    </dd>
                  </div>
                ))}
              </dl>
              <h2>The API</h2>
              {caseStudy.apiContracts.map((ep) => (
                <section key={`${ep.method} ${ep.path}`}>
                  <h3>
                    <code>
                      {ep.method} {ep.path}
                    </code>
                  </h3>
                  <p>
                    {renderInlineCode(ep.purpose)}
                    {ep.idempotent && " Safe to send twice."}
                  </p>
                  {ep.samplePayload && <pre>{ep.samplePayload}</pre>}
                </section>
              ))}
            </div>
          ) : (
            <div className="book-notes">
              {caseStudy.deepDives.map((dd) => (
                <section key={dd.title}>
                  <h2>{dd.title}</h2>
                  <p>
                    <strong>What goes wrong.</strong> {renderInlineCode(dd.bottleneck)}
                  </p>
                  <p>
                    <strong>What fixes it.</strong> {renderInlineCode(dd.solution)}
                  </p>
                  <p>
                    <strong>What it costs.</strong> {renderInlineCode(dd.tradeoff)}
                  </p>
                </section>
              ))}
              <h2>Mark yourself</h2>
              <p>Tick what you covered. You have {computedScore} of 100 points.</p>
              {caseStudy.rubricChecklist.map((sec, i) => (
                <fieldset key={sec.phase}>
                  <legend>
                    {sec.phase}, {sec.weight} points
                  </legend>
                  {sec.criteria.map((c, n) => (
                    <label key={c} className="writeup-tick">
                      <input name={`rubric-${i}-${n}`} type="checkbox" checked={checkedCriteria.includes(c)} onChange={() => handleToggleCriterion(c)} />
                      <span>{renderInlineCode(c)}</span>
                    </label>
                  ))}
                </fieldset>
              ))}
              <label className="auth-field example-notes">
                <span>What you would say about the trade-offs</span>
                <textarea name="caseRubricNotes" value={notes} onChange={(e) => setNotes(e.target.value)} rows={4} />
              </label>
              <button type="button" className="btn-primary" onClick={handleSaveNotes} disabled={savingRubric}>
                {savingRubric ? "Saving…" : "Save"}
              </button>
            </div>
          )}
        </div>
        <footer className="guide-sources">
          <ReportIssueButton topicId={caseStudy.id} blockId={`section:${tab}`} blockLabel={TABS.find((t) => t.id === tab)!.label} compact={false} />
        </footer>
      </article>
      {drawer}
    </div>
  );
};
