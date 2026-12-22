import { Suspense, lazy, useEffect, useState } from "react";
import { ArrowRight, CircleCheck, Hammer } from "lucide-react";
import { buildApi, type BuildCourse, type StepId } from "../../api/build";

// The editor and Python judge come with a module, not with the course map.
const ModuleView = lazy(() => import("./ModuleView"));

interface Props {
  moduleId?: string;
  step?: string;
  onOpen: (moduleId?: string, step?: string) => void;
  onOpenGuide: (id: string) => void;
  onOpenDrill: (id: string) => void;
}

/** The Build course: the map, or one module. */
export function BuildView({ moduleId, step, onOpen, onOpenGuide, onOpenDrill }: Props) {
  if (moduleId) {
    return (
      <Suspense fallback={<div className="library-body library-empty">Loading…</div>}>
        <ModuleView key={moduleId} moduleId={moduleId} step={step} onStep={(s) => onOpen(moduleId, s)} onBack={() => onOpen()} onOpenGuide={onOpenGuide} onOpenDrill={onOpenDrill} />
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
  if (error) return <div className="library-body library-empty">Couldn't load the course: {error}</div>;
  if (!course) return <div className="library-body library-empty">Loading…</div>;
  const all = course.parts.flatMap((p) => p.modules);
  // The one thing to do now: the first open module that isn't finished, else the first open one.
  const open = all.filter((m) => m.open);
  const now = open.find((m) => (m.done?.length ?? 0) < (m.steps?.length ?? 1)) ?? open[0];
  const nextStep: StepId | undefined = now?.steps?.find((s) => !now.done?.includes(s));
  const total = now?.steps?.length ?? 0;
  const done = now?.done?.length ?? 0;
  let number = 0;
  return (
    <div className="library-body build-map">
      <h1 className="build-title">{course.title}</h1>
      <p className="build-lede">{course.summary}</p>
      {now && (
        <section className="build-now">
          <div>
            <span className="build-kicker">{done === total && total ? "Finished" : now.started ? "Continue here" : "Start here"}</span>
            <h2>
              Module {all.indexOf(now) + 1}: {now.title}
            </h2>
            <p>
              <strong>The ticket:</strong> {now.ticket}.
            </p>
            <p>
              <strong>At the end:</strong> {now.outcome}
            </p>
            <p className="build-meta">
              About {Math.round((now.minutes ?? 60) / 30) / 2} hours, in {total} steps. You write Python in the browser, and your work is saved as you go.
            </p>
          </div>
          <div className="build-now-side">
            <button className="btn-primary" onClick={() => onOpen(now.id, nextStep ?? now.steps?.[0])}>
              {done === total && total ? "Look back at your work" : now.started ? "Continue" : "Open the ticket"} <ArrowRight size={15} aria-hidden />
            </button>
            {now.started && (
              <span className="build-meta">
                {done} of {total} steps done
              </span>
            )}
          </div>
        </section>
      )}
      <h2 className="build-sub">The whole course</h2>
      <p className="build-meta">
        {open.length === all.length ? "Take the modules in order. Each one builds on the ones before." : `The first ${open.length === 1 ? "module is" : `${open.length} modules are`} open. The others are being written, in this order.`}
      </p>
      <ol className="build-parts">
        {course.parts.map((p, i) => (
          <li key={p.title}>
            <h3>
              Part {i + 1}: {p.title}
            </h3>
            <ol>
              {p.modules.map((m) => {
                number += 1;
                const finished = m.open && (m.done?.length ?? 0) === (m.steps?.length ?? -1);
                const body = (
                  <>
                    <span className="build-n">{finished ? <CircleCheck size={15} aria-label="finished" /> : number}</span>
                    <span>
                      <strong>{m.title}</strong>
                      <span className="build-ticket">{m.ticket}</span>
                    </span>
                  </>
                );
                return (
                  <li key={m.id} data-open={m.open}>
                    {m.open ? <button onClick={() => onOpen(m.id)}>{body}</button> : <div>{body}</div>}
                  </li>
                );
              })}
            </ol>
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Shown on the two old Library pages that the Build course has replaced. They have no tab any more. */
export function BuildNotice({ what, onOpen }: { what: "shelf" | "lab"; onOpen: () => void }) {
  return (
    <div className="build-notice">
      <Hammer size={15} aria-hidden />
      <span>
        The Build course has replaced this page. Its modules link to {what === "shelf" ? "the readings" : "the drills"} that fit them, and everything here still works.
      </span>
      <button className="link-btn" onClick={onOpen}>
        Go to Build
      </button>
    </div>
  );
}
