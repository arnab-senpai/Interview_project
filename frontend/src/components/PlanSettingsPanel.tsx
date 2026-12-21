import React, { useState } from "react";
import { toast } from "sonner";
import { prepApi, type PrepPlan } from "../api/prep";
import { day } from "./PrepParts";

interface PlanSettingsPanelProps {
  plan: PrepPlan;
  /** Called after a pause, resume or replan, so the screen reloads the plan. */
  onChanged: () => void;
  /** Open the plan editor (timeline, start, daily time, where you stand, level, language). */
  onEdit?: () => void;
  /** Weeks of unfinished work before the current week; shows "Catch up" when above zero. */
  behind?: boolean;
}

const LANGUAGE: Record<PrepPlan["language"], string> = { python: "Python", java: "Java" };

function mins(m: number): string {
  if (m < 60) return `${m} min`;
  const h = m / 60;
  return `${Number.isInteger(h) ? h : h.toFixed(1)} h`;
}

/** The plan's settings and controls: edit, take a break and resume, and replan to catch up. */
export const PlanSettingsPanel: React.FC<PlanSettingsPanelProps> = ({ plan, onChanged, onEdit, behind = true }) => {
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
  const replan = () =>
    run(async () => {
      const r = await prepApi.replan();
      return r.movedWeeks
        ? `Replanned: week ${r.week} starts this week and the plan ends ${day(r.plan.endDate)}.`
        : "Nothing to catch up: earlier weeks are done.";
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
        {plan.timelineWeeks}-week plan · {day(plan.startDate)} to {day(plan.endDate)}
      </p>
      <p className="today-side-line">
        {mins(plan.weekdayMinutes)} on weekdays, {mins(plan.weekendMinutes)} at weekends · {LANGUAGE[plan.language]}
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
            {behind && (
              <button className="btn-secondary" onClick={() => void replan()} disabled={busy} title="Make the earliest unfinished week this week">
                Replan to catch up
              </button>
            )}
          </>
        )}
      </div>
    </section>
  );
};
