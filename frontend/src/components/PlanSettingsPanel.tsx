import React, { useState } from "react";
import { toast } from "sonner";
import { prepApi, type PrepPlan, type PrepPlanChange } from "../api/prep";
import { day } from "./PrepParts";

interface PlanSettingsPanelProps {
  plan: PrepPlan;
  /** Called after a pause, resume or replan, so the screen reloads the plan. */
  onChanged: () => void;
  /** Open the plan editor (timeline, start, daily time, where you stand, target level). */
  onEdit?: () => void;
  /** The latest change made from the pace check-in, which can be undone. */
  lastChange?: PrepPlanChange | null;
}

const LEVEL: Record<PrepPlan["level"], string> = { sde1: "SDE-1", sde2: "SDE-2", senior: "Senior or Staff" };

function mins(m: number): string {
  if (m < 60) return `${m} min`;
  const h = m / 60;
  return `${Number.isInteger(h) ? h : h.toFixed(1)} h`;
}

/** The plan's settings and controls: edit, take a break and resume, and undo the last check-in change. */
export const PlanSettingsPanel: React.FC<PlanSettingsPanelProps> = ({ plan, onChanged, onEdit, lastChange = null }) => {
  const [busy, setBusy] = useState(false);
  const paused = Boolean(plan.pausedOn);

  const run = async (fn: () => Promise<string>) => {
    setBusy(true);
    try {
      toast.success(await fn());
      onChanged();
    } catch (e) {
      toast.error((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const pause = () =>
    run(async () => {
      await prepApi.pause();
      return "Plan paused. Nothing falls behind until you resume.";
    });
  const resume = () =>
    run(async () => {
      const p = await prepApi.resume();
      return `Welcome back. The plan now ends ${day(p.endDate)}.`;
    });
  const undo = () =>
    run(async () => {
      const r = await prepApi.undoPlanChange();
      return `Undone. The plan ends ${day(r.plan.endDate)} again.`;
    });

  return (
    <section className="card today-side" aria-label="Your plan">
      <div className="today-side-head">
        <span>Your plan</span>
        {onEdit && (
          <button className="link-btn" onClick={onEdit} disabled={busy}>
            Edit
          </button>
        )}
      </div>
      <p className="today-side-line">
        {plan.timelineWeeks}-week plan for {LEVEL[plan.level]} · {day(plan.startDate)} to {day(plan.endDate)}
      </p>
      <p className="today-side-line">
        {mins(plan.weekdayMinutes)} on weekdays, {plan.weekendMinutes ? `${mins(plan.weekendMinutes)} at weekends` : "weekends free"}
      </p>
      {plan.leftOut?.minutes > 0 && (
        <p className="today-side-line">
          Leaves out {plan.leftOut.problems} problems and {plan.leftOut.lldLessons + plan.leftOut.lldProblems + plan.leftOut.hldLessons + plan.leftOut.designs} lessons and designs, all still in the Library.
        </p>
      )}
      {plan.fits === false && (
        <p className="today-side-line" data-tone="warn">
          The essentials need about {mins(plan.weekdayMinutesNeeded)} on a weekday at this length. Go at your pace, or give it more weeks.
        </p>
      )}
      {paused && <p className="today-side-line">On a break since {day(plan.pausedOn!)}. Your week stays put until you resume.</p>}
      <div className="today-actions">
        {paused ? (
          <button className="btn-primary" onClick={() => void resume()} disabled={busy}>
            Resume the plan
          </button>
        ) : (
          <>
            <button className="btn-secondary" onClick={() => void pause()} disabled={busy}>
              Take a break
            </button>
            {lastChange && (
              <button className="btn-secondary" onClick={() => void undo()} disabled={busy} title={`Changed ${day(lastChange.createdAt.slice(0, 10))}`}>
                Undo last plan change
              </button>
            )}
          </>
        )}
      </div>
    </section>
  );
};
