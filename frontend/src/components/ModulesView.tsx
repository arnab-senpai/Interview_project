import React, { useMemo, useRef, useState } from "react";
import type { HldModuleItem } from "../api/client";
import { renderInlineCode } from "../utils/format";
import { NotesDrawer } from "./NotesDrawer";

interface ModulesViewProps {
  modules: HldModuleItem[];
  topicMetaById: Record<string, { title: string; ready: boolean; kind: "lesson" | "case_study" }>;
  onOpenTopic: (topicId: string) => void;
  onNoteSaved?: () => void;
}

function buildModuleMarkdown(mod: HldModuleItem): string {
  const lines: string[] = [];
  lines.push(`# Module ${mod.moduleNumber}: ${mod.title}`);
  lines.push("");
  lines.push(`**Sources:** ${mod.ddiaSources.join(" · ")} | ${mod.tppSources.join(" · ")}`);
  lines.push("");
  lines.push("## 1. Deep-Dive Theoretical Foundations");
  for (const f of mod.deepDiveFoundations) {
    lines.push(`\n### ${f.heading}`);
    lines.push(`- **Core Principle:** ${f.corePrinciple}`);
    lines.push(`- **Mechanics & Constraints:** ${f.mechanicsAndConstraints}`);
    lines.push(`- **Pragmatic Application:** ${f.tppApplication}`);
    if (f.keyMetricsOrFormulas.length > 0) {
      lines.push(`- **Key Metrics & Formulas:** ${f.keyMetricsOrFormulas.join(" | ")}`);
    }
  }
  lines.push("");
  lines.push("## 2. Core Architectural Trade-offs Matrix");
  lines.push("| Option / Technique | Pros | Cons / Bottlenecks | Ideal Workload / Use Case |");
  lines.push("| :--- | :--- | :--- | :--- |");
  for (const r of mod.tradeoffsMatrix) {
    lines.push(`| ${r.option} | ${r.pros} | ${r.consBottlenecks} | ${r.idealWorkload} |`);
  }
  lines.push("");
  lines.push(`## 3. High-Level Design Case Study: ${mod.caseStudy.systemName}`);
  lines.push(`\n> ${mod.caseStudy.problemStatement}`);
  lines.push("\n### Requirements (Functional & Non-Functional)");
  mod.caseStudy.functionalRequirements.forEach((r) => lines.push(`- **Functional:** ${r}`));
  mod.caseStudy.nonFunctionalRequirements.forEach((r) => lines.push(`- **Non-Functional:** ${r}`));
  lines.push("\n### Traffic, Storage & Throughput Estimates");
  lines.push(`${mod.caseStudy.trafficSummary}\n`);
  mod.caseStudy.estimates.forEach((e) => lines.push(`- **${e.label}:** ${e.calculation} → **${e.result}**`));
  lines.push("\n### High-Level Component Architecture (Data Flow & Services)");
  lines.push(`\`${mod.caseStudy.architectureFlow}\`\n`);
  mod.caseStudy.services.forEach((s) => lines.push(`- **${s.name}** (${s.technologyChoice}): ${s.responsibility}`));
  lines.push("\n### Data Model & Storage Engine Choices");
  lines.push(mod.caseStudy.dataModelAndStorage);
  lines.push("\n### Detailed Design: Deep Dives into Bottlenecks & Edge Cases");
  for (const dd of mod.caseStudy.deepDives) {
    lines.push(`\n#### ${dd.title}`);
    lines.push(`- **Failure Scenario:** ${dd.failureScenario}`);
    lines.push(`- **Mitigation Mechanics:** ${dd.mitigationMechanics}`);
    lines.push(`- **ETC Trade-off:** ${dd.etcTradeoff}`);
  }
  lines.push("");
  lines.push("## 4. Candidate Interview Rubric & Scoring Guide");
  lines.push(`\n- **Level 1 (Junior / Mid-level):** ${mod.candidateRubric.juniorMid.summary}`);
  mod.candidateRubric.juniorMid.signals.forEach((s) => lines.push(`  - ${s}`));
  lines.push(`\n- **Level 2 (Senior):** ${mod.candidateRubric.senior.summary}`);
  mod.candidateRubric.senior.signals.forEach((s) => lines.push(`  - ${s}`));
  lines.push(`\n- **Level 3 (Staff / Principal):** ${mod.candidateRubric.staffPrincipal.summary}`);
  mod.candidateRubric.staffPrincipal.signals.forEach((s) => lines.push(`  - ${s}`));
  lines.push("");
  return lines.join("\n");
}

/** The six book notes: one page of text each, with the system designed from it. */
export const ModulesView: React.FC<ModulesViewProps> = ({
  modules,
  topicMetaById,
  onOpenTopic,
  onNoteSaved,
}) => {
  const [selectedId, setSelectedId] = useState<string>(() => modules[0]?.id ?? "module-1");
  const [notesOpen, setNotesOpen] = useState(false);
  const scroller = useRef<HTMLDivElement>(null);

  const activeModule = useMemo(
    () => modules.find((m) => m.id === selectedId) ?? modules[0] ?? null,
    [modules, selectedId]
  );

  const handleExportMd = () => {
    if (!activeModule) return;
    const md = buildModuleMarkdown(activeModule);
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeModule.id}-${activeModule.caseStudy.systemName.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!activeModule) return <div className="guide-scroll learn-loading">Loading…</div>;

  const study = activeModule.caseStudy;
  const links = [...activeModule.linkedLessonIds, ...activeModule.linkedCaseStudyIds].filter((id) => topicMetaById[id]?.ready);
  const levels = [
    { title: "Junior and mid", ...activeModule.candidateRubric.juniorMid },
    { title: "Senior", ...activeModule.candidateRubric.senior },
    { title: "Staff and principal", ...activeModule.candidateRubric.staffPrincipal },
  ];
  const pick = (id: string) => {
    setSelectedId(id);
    scroller.current?.scrollTo({ top: 0 });
  };

  return (
    <div className="guide-split book-split">
      <aside className="guide-rail">
        <nav className="guide-outline" aria-label="Book notes">
          <ol>
            {modules.map((m) => (
              <li key={m.id}>
                <button type="button" aria-current={m.id === activeModule.id ? "page" : undefined} onClick={() => pick(m.id)}>
                  {m.title}
                </button>
              </li>
            ))}
          </ol>
        </nav>
      </aside>
      <div className="guide-scroll" ref={scroller}>
        <article className="guide-article">
          <header className="guide-head">
            <label className="book-pick">
              <span className="visually-hidden">Book notes</span>
              <select value={activeModule.id} onChange={(e) => pick(e.target.value)}>
                {modules.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.title}
                  </option>
                ))}
              </select>
            </label>
            <p className="guide-facts">Book notes, {activeModule.moduleNumber} of {modules.length}</p>
            <h1 className="guide-title">{activeModule.title}</h1>
            <p className="guide-summary">
              Notes on Designing Data-Intensive Applications, with one system designed from them: {study.systemName}.
            </p>
            <p className="book-tools">
              <button type="button" className="link-btn" onClick={() => setNotesOpen(true)}>
                Take a note
              </button>
              <button type="button" className="link-btn" onClick={handleExportMd}>
                Download as Markdown
              </button>
            </p>
          </header>
          <div className="guide-body">
            <div className="book-notes">
              <h2>The ideas</h2>
              {activeModule.deepDiveFoundations.map((sec) => (
                <section key={sec.heading}>
                  <h3>{sec.heading.replace(/^\d+(\.\d+)*\s+/, "")}</h3>
                  <p>{renderInlineCode(sec.corePrinciple)}</p>
                  <p>{renderInlineCode(sec.mechanicsAndConstraints)}</p>
                  <p>
                    <strong>Rule of thumb.</strong> {renderInlineCode(sec.tppApplication)}
                  </p>
                  {sec.keyMetricsOrFormulas.length > 0 && (
                    <ul>
                      {sec.keyMetricsOrFormulas.map((m) => (
                        <li key={m}>{renderInlineCode(m)}</li>
                      ))}
                    </ul>
                  )}
                </section>
              ))}

              <h2>How the options compare</h2>
              <div className="book-table" tabIndex={0} role="region" aria-label="How the options compare">
                <table className="trace-table">
                  <thead>
                    <tr>
                      <th>Option</th>
                      <th>Good at</th>
                      <th>Costs you</th>
                      <th>Use it for</th>
                    </tr>
                  </thead>
                  <tbody>
                    {activeModule.tradeoffsMatrix.map((row) => (
                      <tr key={row.option}>
                        <th scope="row">{renderInlineCode(row.option)}</th>
                        <td>{renderInlineCode(row.pros)}</td>
                        <td>{renderInlineCode(row.consBottlenecks)}</td>
                        <td>{renderInlineCode(row.idealWorkload)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <h2>One system from these ideas: {study.systemName}</h2>
              <p>{renderInlineCode(study.problemStatement)}</p>
              <h3>What it has to do</h3>
              <ul>
                {[...study.functionalRequirements, ...study.nonFunctionalRequirements].map((r) => (
                  <li key={r}>{renderInlineCode(r)}</li>
                ))}
              </ul>
              <h3>The numbers</h3>
              <p>{renderInlineCode(study.trafficSummary)}</p>
              <dl>
                {study.estimates.map((e) => (
                  <div key={e.label}>
                    <dt>{e.label}</dt>
                    <dd>
                      <strong>{e.result}</strong>
                      <p>{renderInlineCode(e.calculation)}</p>
                    </dd>
                  </div>
                ))}
              </dl>
              <h3>The parts</h3>
              <p>{study.architectureFlow}</p>
              <dl>
                {study.services.map((svc) => (
                  <div key={svc.name}>
                    <dt>{svc.name}</dt>
                    <dd>
                      {svc.technologyChoice}
                      <p>{renderInlineCode(svc.responsibility)}</p>
                    </dd>
                  </div>
                ))}
              </dl>
              <h3>What it stores</h3>
              <p>{renderInlineCode(study.dataModelAndStorage)}</p>
              {study.deepDives.map((dd) => (
                <section key={dd.title}>
                  <h3>{dd.title}</h3>
                  <p>
                    <strong>What goes wrong.</strong> {renderInlineCode(dd.failureScenario)}
                  </p>
                  <p>
                    <strong>What fixes it.</strong> {renderInlineCode(dd.mitigationMechanics)}
                  </p>
                  <p>
                    <strong>What it costs.</strong> {renderInlineCode(dd.etcTradeoff)}
                  </p>
                </section>
              ))}

              <h2>What interviewers listen for</h2>
              {levels.map((l) => (
                <section key={l.title}>
                  <h3>{l.title}</h3>
                  <p>{renderInlineCode(l.summary)}</p>
                  <ul>
                    {l.signals.map((s) => (
                      <li key={s}>{renderInlineCode(s)}</li>
                    ))}
                  </ul>
                </section>
              ))}
            </div>
          </div>
          <footer className="guide-sources">
            <h2>Sources</h2>
            <ul>
              {[...activeModule.ddiaSources, ...activeModule.tppSources].map((s) => (
                <li key={s}>{s.replace(/^DDIA /, "Designing Data-Intensive Applications, chapter ").replace("chapter Chapter", "chapter")}</li>
              ))}
            </ul>
            {links.length > 0 && (
              <>
                <h2>Related lessons</h2>
                <ul>
                  {links.map((id) => (
                    <li key={id}>
                      <button type="button" className="link-btn" onClick={() => onOpenTopic(id)}>
                        {topicMetaById[id].title}
                      </button>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </footer>
        </article>
      </div>
      <NotesDrawer open={notesOpen} topicId={activeModule.id} topicTitle={activeModule.title} onClose={() => setNotesOpen(false)} onNoteSaved={onNoteSaved} />
    </div>
  );
};
