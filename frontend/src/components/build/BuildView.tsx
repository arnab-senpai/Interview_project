import { Suspense, lazy, useEffect, useState } from "react";
import { buildApi, type BuildCourse, type StepId } from "../../api/build";

// The editor and Python judge come with a module, not with the course map.
const ModuleView = lazy(() => import("./ModuleView"));

interface Props {
  moduleId?: string;
  step?: string;
  onOpen: (moduleId?: string, step?: string) => void;
  onOpenGuide: (id: string) => void;
}

/** The Build course: the map, or one module. */
export function BuildView({ moduleId, step, onOpen, onOpenGuide }: Props) {
  if (moduleId) {
    return (
      <Suspense fallback={<div className="learn-home plan-page learn-loading">Loading…</div>}>
        <ModuleView key={moduleId} moduleId={moduleId} step={step} onStep={(s) => onOpen(moduleId, s)} onBack={() => onOpen()} onOpenGuide={onOpenGuide} />
      </Suspense>
    );
  }
  return <CourseMap onOpen={onOpen} />;
}

function CourseMap({ onOpen }: Pick<Props, "onOpen">) {
  const [course, setCourse] = useState<BuildCourse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    buildApi.course().then(setCourse, (e) => setError(String(e?.message ?? e)));
  }, []);
  if (error) return <div className="learn-home plan-page learn-loading">Couldn't load the course: {error}</div>;
  if (!course) return <div className="learn-home plan-page learn-loading">Loading…</div>;
  const all = course.parts.flatMap((p) => p.modules);
  // The one thing to do now: the first open module that isn't finished, else the first open one.
  const open = all.filter((m) => m.open);
  const now = open.find((m) => (m.done?.length ?? 0) < (m.steps?.length ?? 1)) ?? open[0];
  const nextStep: StepId | undefined = now?.steps?.find((s) => !now.done?.includes(s));
  const total = now?.steps?.length ?? 0;
  const done = now?.done?.length ?? 0;
  const finishedNow = done === total && total > 0;
  let number = 0;
  return (
    <div className="learn-home plan-page build-map">
      <header>
        <h1 className="page-title">{course.title}</h1>
        <p className="page-sub">{course.summary}</p>
      </header>
      {now && (
        <section className="next-up">
          <p className="next-up-line">
            <span>
              Module {all.indexOf(now) + 1}, about {Math.round((now.minutes ?? 60) / 30) / 2} hours in {total} steps
            </span>
            {now.started && (
              <span>
                {done} of {total} done
              </span>
            )}
          </p>
          <h2>{now.title}</h2>
          <p>
            {now.ticket}. {now.outcome}
          </p>
          <div className="next-up-actions">
            <button className="btn-primary" onClick={() => onOpen(now.id, nextStep ?? now.steps?.[0])}>
              {finishedNow ? "Look back at your work" : now.started ? "Continue" : "Open the ticket"}
            </button>
          </div>
        </section>
      )}
      {open.length < all.length && <p className="day-note">The first {open.length} modules are open. The others are being written, in this order.</p>}
      {course.parts.map((p) => (
        <section key={p.title} className="lesson-group">
          <h2 className="day-h2">{p.title}</h2>
          <ul className="lesson-rows">
            {p.modules.map((m) => {
              number += 1;
              const steps = m.steps?.length ?? 0;
              const made = m.done?.length ?? 0;
              const row = (
                <>
                  <span>
                    <span className="lesson-name">
                      {number}. {m.title}
                    </span>
                    <small>{m.ticket}</small>
                  </span>
                  <span className="lesson-fact">{m.minutes ? `${Math.round(m.minutes / 30) / 2} h` : ""}</span>
                  <span className="lesson-fact">{!m.open ? "Not open yet" : steps && made === steps ? "Finished" : made ? `${made} of ${steps}` : ""}</span>
                </>
              );
              return (
                <li key={m.id}>
                  {m.open ? (
                    <button className="lesson-row" onClick={() => onOpen(m.id)}>
                      {row}
                    </button>
                  ) : (
                    <div className="lesson-row">{row}</div>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </div>
  );
}
