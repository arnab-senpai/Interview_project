import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { BookOpen, Layers, Sparkles, X } from "lucide-react";
import type { HldModuleItem } from "../api/client";
import type { HldExplorerLesson } from "../types/hld";
import { renderInlineCode } from "../utils/format";

interface DeepDiveDrawerProps {
  open: boolean;
  lesson: HldExplorerLesson | null;
  linkedModule?: HldModuleItem | null;
  onClose: () => void;
}

/**
 * Slide-over architectural reference sheet pairing topic-level DDIA/first-principles notes
 * with the linked Staff-level HLD module foundations and candidate rubric.
 */
export const DeepDiveDrawer: React.FC<DeepDiveDrawerProps> = ({
  open,
  lesson,
  linkedModule,
  onClose,
}) => {
  const [tab, setTab] = useState<"topic" | "module">("topic");

  const activeTab = linkedModule ? tab : "topic";

  return (
    <AnimatePresence>
      {open && lesson && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
          onClick={onClose}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(3, 5, 14, 0.68)",
            zIndex: 60,
            display: "flex",
            justifyContent: "flex-end",
          }}
        >
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 360, damping: 34 }}
            onClick={(e) => e.stopPropagation()}
            style={{
              width: "min(600px, 94vw)",
              height: "100%",
              background: "var(--bg-surface-solid)",
              borderLeft: "1px solid var(--border)",
              padding: "22px 26px",
              overflowY: "auto",
              display: "flex",
              flexDirection: "column",
              gap: 16,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
              <div>
                <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600, color: "var(--accent)" }}>
                  {linkedModule
                    ? `Module ${linkedModule.moduleNumber} · first principles and DDIA`
                    : "First principles and DDIA"}
                </div>
                <h2 className="mono" style={{ margin: "2px 0 0", fontSize: "var(--text-lg)" }}>
                  {lesson.title}
                </h2>
              </div>
              <button className="icon-btn" aria-label="Close deep read drawer" onClick={onClose}>
                <X size={15} />
              </button>
            </div>

            {linkedModule && (
              <div className="hud-segmented" style={{ alignSelf: "flex-start" }}>
                <button
                  onClick={() => setTab("topic")}
                  className={`hud-seg-btn ${activeTab === "topic" ? "active" : ""}`}
                >
                  <BookOpen size={11} style={{ marginRight: 5, verticalAlign: -1 }} />
                  Topic Story & Trade-Offs
                </button>
                <button
                  onClick={() => setTab("module")}
                  className={`hud-seg-btn ${activeTab === "module" ? "active" : ""}`}
                >
                  <Layers size={11} style={{ marginRight: 5, verticalAlign: -1 }} />
                  Module {linkedModule.moduleNumber} reference design
                </button>
              </div>
            )}

            {activeTab === "topic" ? (
              <>
                {lesson.firstPrinciplesStory && (
                  <div className="card">
                    <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600, color: "var(--accent)", marginBottom: 6 }}>
                      Why this exists
                    </div>
                    <div style={{ fontSize: "var(--text-sm)", lineHeight: 1.65 }}>
                      {renderInlineCode(lesson.firstPrinciplesStory)}
                    </div>
                  </div>
                )}

                <div className="card key-insight">
                  <div className="key-insight-label">Key takeaways</div>
                  <ul className="key-insight-body" style={{ margin: "0 0 0 18px", padding: 0 }}>
                    {lesson.keyTakeaways.map((kt, i) => (
                      <li key={i} style={{ marginBottom: 4 }}>
                        {renderInlineCode(kt)}
                      </li>
                    ))}
                  </ul>
                </div>

                {lesson.ddiaAnchors?.map((anc, i) => (
                  <div key={i} className="card">
                    <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600, color: "var(--ink-secondary)" }}>
                      {anc.chapter}
                    </div>
                    <div style={{ fontSize: "var(--text-sm)", marginTop: 4 }}>
                      <strong>{anc.concept}:</strong> {renderInlineCode(anc.whyItMatters)}
                    </div>
                  </div>
                ))}

                {lesson.pragmaticTips?.map((tip, i) => (
                  <div key={i} className="card">
                    <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600, color: "var(--success)" }}>
                      {tip.principle}
                    </div>
                    <div style={{ fontSize: "var(--text-sm)", marginTop: 4 }}>{renderInlineCode(tip.tip)}</div>
                    <div style={{ fontSize: "var(--text-sm)", color: "var(--ink-muted)", marginTop: 4 }}>
                      Applied: {renderInlineCode(tip.application)}
                    </div>
                  </div>
                ))}

                {lesson.tradeoffs.map((t, i) => (
                  <div key={i} className="card">
                    <div className="mono" style={{ fontWeight: 600, fontSize: "var(--text-sm)" }}>
                      {renderInlineCode(t.option)}
                    </div>
                    <div style={{ fontSize: "var(--text-sm)", color: "var(--accent)", marginTop: 2 }}>
                      Best for: {renderInlineCode(t.bestFor)}
                    </div>
                    <div style={{ marginTop: 6, fontSize: "var(--text-sm)" }}>
                      <strong style={{ color: "var(--success)" }}>Pros:</strong>{" "}
                      {renderInlineCode(t.pros.join(" · "))}
                    </div>
                    <div style={{ marginTop: 4, fontSize: "var(--text-sm)" }}>
                      <strong style={{ color: "var(--danger)" }}>Cons:</strong>{" "}
                      {renderInlineCode(t.cons.join(" · "))}
                    </div>
                  </div>
                ))}
              </>
            ) : (
              linkedModule && (
                <>
                  <div className="card">
                    <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600, color: "var(--ink-secondary)" }}>
                      <Sparkles size={12} style={{ marginRight: 5, verticalAlign: -2 }} />
                      {linkedModule.title}
                    </div>
                    <div style={{ fontSize: "var(--text-sm)", color: "var(--ink-muted)", marginTop: 6 }}>
                      {linkedModule.ddiaSources.join(" · ")} | {linkedModule.tppSources.join(" · ")}
                    </div>
                  </div>

                  {linkedModule.deepDiveFoundations.map((sec, idx) => (
                    <div key={idx} className="card">
                      <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600, color: "var(--accent)" }}>
                        {sec.heading}
                      </div>
                      <p style={{ fontSize: "var(--text-sm)", lineHeight: 1.55, margin: "6px 0" }}>
                        {renderInlineCode(sec.corePrinciple)}
                      </p>
                      <div style={{ fontSize: "var(--text-sm)", lineHeight: 1.55, color: "var(--ink-secondary)" }}>
                        <strong>Mechanics:</strong> {renderInlineCode(sec.mechanicsAndConstraints)}
                      </div>
                      <div style={{ fontSize: "var(--text-sm)", color: "var(--success)", marginTop: 6 }}>
                        <strong>Pragmatic Principle:</strong> {renderInlineCode(sec.tppApplication)}
                      </div>
                    </div>
                  ))}

                  {linkedModule.tradeoffsMatrix.map((row, idx) => (
                    <div key={idx} className="card">
                      <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600 }}>
                        {renderInlineCode(row.option)}
                      </div>
                      <div style={{ fontSize: "var(--text-sm)", color: "var(--accent)", marginTop: 3 }}>
                        Ideal Workload: {renderInlineCode(row.idealWorkload)}
                      </div>
                      <div style={{ fontSize: "var(--text-sm)", marginTop: 5 }}>
                        <strong style={{ color: "var(--success)" }}>Strengths:</strong> {renderInlineCode(row.pros)}
                      </div>
                      <div style={{ fontSize: "var(--text-sm)", marginTop: 3 }}>
                        <strong style={{ color: "var(--danger)" }}>Bottlenecks:</strong>{" "}
                        {renderInlineCode(row.consBottlenecks)}
                      </div>
                    </div>
                  ))}

                  <div className="card">
                    <div className="mono" style={{ fontSize: "var(--text-sm)", fontWeight: 600, color: "var(--accent)", marginBottom: 8 }}>
                      Staff candidate rubric
                    </div>
                    <div style={{ fontSize: "var(--text-sm)", marginBottom: 8 }}>
                      <strong className="mono" style={{ color: "var(--ink-muted)" }}>Junior/Mid:</strong>{" "}
                      {renderInlineCode(linkedModule.candidateRubric.juniorMid.summary)}
                    </div>
                    <div style={{ fontSize: "var(--text-sm)", marginBottom: 8 }}>
                      <strong className="mono" style={{ color: "var(--accent)" }}>Senior:</strong>{" "}
                      {renderInlineCode(linkedModule.candidateRubric.senior.summary)}
                    </div>
                    <div style={{ fontSize: "var(--text-sm)" }}>
                      <strong className="mono" style={{ color: "var(--ink-secondary)" }}>Staff / Principal:</strong>{" "}
                      {renderInlineCode(linkedModule.candidateRubric.staffPrincipal.summary)}
                    </div>
                  </div>
                </>
              )
            )}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};
