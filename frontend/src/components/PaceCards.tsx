import React, { useState } from "react";
import { toast } from "sonner";
import { ArrowRight, RefreshCw } from "lucide-react";
import { prepApi, type CheckinChoice, type PrepCheckinOption, type PrepPace, type PrepRhythm, type PrepWelcomeBack, type PlanCounts } from "../api/prep";
import { day } from "./PrepParts";

/** Where the learner is against the suggested pace, in plain words. Never a count of overdue items. */
export function paceLine(pace: PrepPace | undefined): string | null {
  if (!pace) return null;
  const finish = pace.projectedFinish && pace.projectedFinish > pace.endDate ? ` At your recent pace you finish around ${day(pace.projectedFinish)}.` : "";
  switch (pace.state) {
    case "ahead":
      return "A little ahead of the suggested pace.";
    case "on_pace":
      return "On the suggested pace.";
    case "a_little_behind":
      return `A few days behind the suggested pace. Nothing is overdue; it carries forward.${finish}`;
    case "behind": {
      const weeks = Math.max(1, Math.round(pace.lagDays / 5));
      return `About ${weeks} week${weeks === 1 ? "" : "s"} behind the suggested pace.${finish}`;
    }
  }
}

function dropsText(d: PlanCounts): string {
  const parts: string[] = [];
  if (d.problems) parts.push(`${d.problems} problem${d.problems === 1 ? "" : "s"}`);
  const lessons = d.lldLessons + d.lldProblems + d.hldLessons;
  if (lessons) parts.push(`${lessons} lesson${lessons === 1 ? "" : "s"}`);
  if (d.designs) parts.push(`${d.designs} design${d.designs === 1 ? "" : "s"}`);
  if (d.mocks) parts.push(`${d.mocks} mock${d.mocks === 1 ? "" : "s"}`);
  return parts.length ? parts.join(", ") : "nothing";
}

function optionTitle(o: PrepCheckinOption): string {
  if (o.choice === "push") return "Move the finish";
  if (o.choice === "add_time") return "Keep everything, add a little time";
  return o.dropsItems ? "Keep the finish, trim extras" : "Keep the finish, with fuller days";
}

function optionText(o: PrepCheckinOption): string {
  if (o.choice === "push") return `Everything stays in. The plan ends ${day(o.endDate)}.`;
  if (o.choice === "trim") {
    const drops = o.dropsItems ? ` Leaves out ${dropsText(o.drops)}, all still in the Library.` : "";
    if (!o.fits) return `Ends ${day(o.endDate)}.${drops} What is left still needs about ${o.dayMinutes} min on a weekday.`;
    return drops ? `Ends ${day(o.endDate)}.${drops}` : `Ends ${day(o.endDate)}. Everything still fits, at about ${o.dayMinutes} min on a weekday.`;
  }
  return `Ends ${day(o.endDate)} with ${o.weekdayMinutes} min on weekdays${o.weekendMinutes ? ` and ${o.weekendMinutes} at weekends` : ""}.`;
}

/** The pace check-in: shown on a new week (or when they open Today) once about a week of work has piled up.
 * Three ways forward plus "keep as is"; every change can be undone from the plan panel. */
export const CheckinCard: React.FC<{ pace: PrepPace; onChanged: () => void }> = ({ pace, onChanged }) => {
  const [busy, setBusy] = useState(false);
  const c = pace.checkin;
  if (!c) return null;
  const answer = async (choice: CheckinChoice | "dismiss") => {
    setBusy(true);
    try {
      await prepApi.checkin(choice);
      toast.success(choice === "dismiss" ? "Kept as is. We won't ask again for two weeks." : `Plan updated. You can undo this from Your plan.`);
      onChanged();
    } catch (e) {
      toast.error((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <section className="card pace-checkin" aria-labelledby="checkin-title">
      <div className="today-kicker">{c.newWeek ? "New week" : "Quick check-in"}</div>
      <h2 id="checkin-title" className="pace-title">
        Life got busy? Let's fit the plan to it.
      </h2>
      <p className="today-sub">
        You're about {c.weeks} week{c.weeks === 1 ? "" : "s"} behind the suggested pace. That's normal, and nothing is overdue. Pick what suits you; you can undo it later.
      </p>
      <div className="pace-options">
        {c.options.map((o) => (
          <button key={o.choice} className="pace-option" onClick={() => void answer(o.choice)} disabled={busy}>
            <span className="pace-option-title">{optionTitle(o)}</span>
            <span className="pace-option-sub">{optionText(o)}</span>
          </button>
        ))}
      </div>
      <button className="link-btn" onClick={() => void answer("dismiss")} disabled={busy}>
        Keep the plan as is
      </button>
    </section>
  );
};

/** After two weeks or more away: a 20-minute warm-up before anything new, with no backlog in sight. */
export const WelcomeBackCard: React.FC<{
  wb: PrepWelcomeBack;
  onReview: () => void;
  children?: React.ReactNode;
}> = ({ wb, onReview, children }) => (
  <section className="card pace-welcome" aria-labelledby="welcome-title">
    <div className="today-kicker">Welcome back</div>
    <h2 id="welcome-title" className="pace-title">
      Good to see you. Start with {wb.minutes} easy minutes.
    </h2>
    <p className="today-sub">
      It's been {wb.daysAway} days. Before anything new, warm up on something you already solved
      {wb.reviewCards > 0 ? ` and ${wb.reviewCards} review card${wb.reviewCards === 1 ? "" : "s"}` : ""}. Today's list below picks up where you left off.
    </p>
    {children}
    {wb.reviewCards > 0 && (
      <div className="today-actions">
        <button className="btn-secondary" onClick={onReview}>
          <RefreshCw size={13} aria-hidden /> {wb.reviewCards} review card{wb.reviewCards === 1 ? "" : "s"}
        </button>
      </div>
    )}
  </section>
);

/** Study days this week against the learner's goal, and weeks in a row that met it. Replaces the daily streak. */
export const RhythmCard: React.FC<{ rhythm: PrepRhythm }> = ({ rhythm }) => (
  <section className="card today-side" aria-label="Weekly rhythm">
    <div className="today-side-head">
      <span>This week</span>
      <span className="today-side-dim">goal {rhythm.goal} days</span>
    </div>
    <div className="pace-dots" aria-hidden>
      {Array.from({ length: rhythm.goal }, (_, i) => (
        <span key={i} data-on={i < rhythm.thisWeek} />
      ))}
    </div>
    <p className="today-side-line">
      {rhythm.metThisWeek
        ? `Goal met: ${rhythm.thisWeek} study day${rhythm.thisWeek === 1 ? "" : "s"}. Anything more is a bonus.`
        : `${rhythm.thisWeek} of ${rhythm.goal} study days. A 20-minute day counts.`}
      {rhythm.weeksInARow > 1 ? ` ${rhythm.weeksInARow} weeks in a row.` : ""}
    </p>
  </section>
);

/** "Short on time?" switch between today's full list and the 20-minute version. */
export const ShortDayToggle: React.FC<{ short: boolean; onToggle: () => void }> = ({ short, onToggle }) => (
  <p className="today-note pace-short">
    {short ? "This is the 20-minute version. It still counts as a study day. " : "Short on time? "}
    <button className="link-btn" onClick={onToggle}>
      {short ? "Show the full day" : "Do the 20-minute version"}
    </button>
    {!short && <ArrowRight size={12} aria-hidden />}
  </p>
);
