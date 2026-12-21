import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  prepApi,
  type LeftOutItem,
  type PlanAnswers,
  type PlanPreview,
  type PrepPlan,
  type PrepPlanResponse,
  type TrackLevel,
  type TrackLevels,
} from "../api/prep";
import { day } from "./PrepParts";

/** Local YYYY-MM-DD. */
function iso(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function todayIso(): string {
  return iso(new Date());
}

/** The coming Monday (today if it is Monday). */
function nextMondayIso(): string {
  const d = new Date();
  d.setDate(d.getDate() + ((8 - d.getDay()) % 7));
  return iso(d);
}

const TIMELINES: Array<{ weeks: number; label: string; line: string }> = [
  { weeks: 4, label: "1 month", line: "The essentials: the patterns, lessons and designs asked most" },
  { weeks: 8, label: "2 months", line: "Essentials plus the next layer in every track" },
  { weeks: 12, label: "3 months", line: "The whole syllabus at the designed pace" },
  { weeks: 16, label: "4 months", line: "The whole syllabus with lighter weeks" },
  { weeks: 26, label: "6 months", line: "The whole syllabus, a little each day" },
];
const WEEKDAY_TIMES = [30, 60, 90, 120, 180];
const WEEKEND_TIMES = [30, 60, 90, 120, 150, 180, 240];
const LEVELS: Array<{ id: TrackLevel; label: string }> = [
  { id: "new", label: "New to this" },
  { id: "rusty", label: "Rusty" },
  { id: "comfortable", label: "Comfortable" },
];
const TRACKS = [
  { id: "dsa", label: "DSA" },
  { id: "lld", label: "LLD" },
  { id: "hld", label: "HLD" },
] as const;

function minutes(m: number): string {
  if (m < 60) return `${m} min`;
  const h = m / 60;
  return `${Number.isInteger(h) ? h : h.toFixed(1)} h`;
}

function plural(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** "40 problems across 12 patterns · 4 LLD lessons, 3 LLD problems · 10 HLD lessons, 4 designs · 2 mocks" */
function countsLine(c: PlanPreview["includes"]): string[] {
  const out = [];
  if (c.problems) out.push(`${plural(c.problems, "problem")} across ${plural(c.patterns, "pattern")}`);
  if (c.lldLessons || c.lldProblems) out.push(`${plural(c.lldLessons, "LLD lesson")}, ${plural(c.lldProblems, "LLD problem")}`);
  if (c.hldLessons || c.designs) out.push(`${plural(c.hldLessons, "HLD lesson")}, ${plural(c.designs, "timed design")}`);
  if (c.mocks) out.push(plural(c.mocks, "mock interview"));
  return out;
}

function leftOutLine(i: LeftOutItem): string {
  if (i.kind === "problems") return i.wholePattern ? `${i.title} (the whole pattern)` : `${i.title}: ${plural(i.count ?? 0, "problem")}`;
  return i.title;
}

function Chips<T extends string | number>({ value, options, onPick, label, render }: { value: T; options: T[]; onPick: (v: T) => void; label: string; render: (v: T) => string }) {
  return (
    <div className="setup-chips" role="radiogroup" aria-label={label}>
      {options.map((o) => (
        <button key={String(o)} type="button" role="radio" aria-checked={o === value} className="setup-chip" data-on={o === value} onClick={() => onPick(o)}>
          {render(o)}
        </button>
      ))}
    </div>
  );
}

interface PlanSetupProps {
  defaults: PrepPlanResponse["defaults"];
  timelines: PrepPlanResponse["timelines"];
  /** The saved plan when changing it; progress is kept. */
  current?: PrepPlan;
  onSaved: () => void;
  onCancel?: () => void;
}

/** Set up the plan, or change it: how long, from when, how much time a day, and (optionally) where you stand.
 * A live preview says what the timeline holds and leaves out before anything is saved. */
export const PlanSetup: React.FC<PlanSetupProps> = ({ defaults, timelines, current, onSaved, onCancel }) => {
  const suggested = (weeks: number) => {
    const t = timelines.find((x) => x.weeks === weeks);
    if (t) return [t.weekdayMinutes, t.weekendMinutes] as const;
    // Custom lengths take the suggestion of the nearest offered timeline at or above them.
    const up = timelines.find((x) => x.weeks >= weeks) ?? timelines[timelines.length - 1];
    return [up?.weekdayMinutes ?? 120, up?.weekendMinutes ?? 150] as const;
  };
  const [weeks, setWeeks] = useState(current?.timelineWeeks ?? 12);
  const [custom, setCustom] = useState(Boolean(current && !TIMELINES.some((t) => t.weeks === current.timelineWeeks)));
  const [start, setStart] = useState(current?.startDate ?? nextMondayIso());
  const [weekday, setWeekday] = useState(current?.weekdayMinutes ?? suggested(12)[0]);
  const [weekend, setWeekend] = useState(current?.weekendMinutes ?? suggested(12)[1]);
  const [timeTouched, setTimeTouched] = useState(Boolean(current));
  const [levels, setLevels] = useState<TrackLevels>(current?.trackLevels ?? {});
  const [level, setLevel] = useState<PrepPlan["level"]>(current?.level ?? (defaults.level as PrepPlan["level"]) ?? "sde2-senior");
  const [language, setLanguage] = useState<PrepPlan["language"]>(current?.language ?? "python");
  const [studyDays, setStudyDays] = useState(current?.studyDays ?? 4);
  const [preview, setPreview] = useState<PlanPreview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const seq = useRef(0);

  const pickWeeks = (w: number) => {
    setWeeks(w);
    if (!timeTouched) {
      const [wd, we] = suggested(w);
      setWeekday(wd);
      setWeekend(we);
    }
  };

  const answers: PlanAnswers = useMemo(
    () => ({ startDate: start, timelineWeeks: weeks, weekdayMinutes: weekday, weekendMinutes: weekend, trackLevels: levels, level, language }),
    [start, weeks, weekday, weekend, levels, level, language],
  );

  useEffect(() => {
    const n = ++seq.current;
    const t = window.setTimeout(() => {
      prepApi.previewPlan(answers).then(
        (p) => n === seq.current && setPreview(p),
        () => undefined,
      );
    }, 200);
    return () => window.clearTimeout(t);
  }, [answers]);

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      await prepApi.savePlan({ ...answers, studyDays });
      onSaved();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const startChoice = start === todayIso() ? "today" : start === nextMondayIso() ? "monday" : "date";
  const weekly = 5 * weekday + 2 * weekend;

  return (
    <section className="card prep-setup plan-setup" aria-labelledby="prep-setup-title">
      <div className="learn-kicker">{current ? "Your plan" : "Set up your plan"}</div>
      <h1 id="prep-setup-title" className="learn-next-title">
        {current ? "Change your plan" : "How long do you want to prepare?"}
      </h1>
      <p className="learn-next-reason">
        Pick a timeline and the plan picks what fits: DSA patterns, LLD from basics and HLD layer by layer, most important first.
        You can change any answer later and keep everything you have done.
      </p>

      <div className="setup-step">
        {current && <h2 className="setup-q">How long do you want to prepare?</h2>}
        <div className="setup-timelines" role="radiogroup" aria-label="Timeline">
          {TIMELINES.map((t) => (
            <button
              key={t.weeks}
              type="button"
              role="radio"
              aria-checked={!custom && weeks === t.weeks}
              className="setup-timeline"
              data-on={!custom && weeks === t.weeks}
              onClick={() => {
                setCustom(false);
                pickWeeks(t.weeks);
              }}
            >
              <strong>{t.label}</strong>
              {t.weeks === 12 && <span className="setup-badge">Most people</span>}
              <span>{t.line}</span>
            </button>
          ))}
          <div className="setup-timeline" data-on={custom}>
            <button type="button" role="radio" aria-checked={custom} className="link-btn setup-custom-btn" onClick={() => setCustom(true)}>
              <strong>Custom</strong>
            </button>
            {custom ? (
              <label className="setup-custom">
                <input
                  type="number"
                  min={3}
                  max={26}
                  value={weeks}
                  aria-label="Weeks"
                  onChange={(e) => pickWeeks(Math.max(3, Math.min(26, Number(e.target.value) || 3)))}
                />
                weeks
              </label>
            ) : (
              <span>Any length from 3 to 26 weeks</span>
            )}
          </div>
        </div>
      </div>

      <div className="setup-step">
        <h2 className="setup-q">When do you start?</h2>
        <div className="setup-chips" role="radiogroup" aria-label="Start">
          <button type="button" role="radio" aria-checked={startChoice === "today"} className="setup-chip" data-on={startChoice === "today"} onClick={() => setStart(todayIso())}>
            Today
          </button>
          <button type="button" role="radio" aria-checked={startChoice === "monday"} className="setup-chip" data-on={startChoice === "monday"} onClick={() => setStart(nextMondayIso())}>
            Next Monday
          </button>
          <label className="setup-date">
            <span>or on</span>
            <input type="date" value={start} onChange={(e) => e.target.value && setStart(e.target.value)} />
          </label>
        </div>
        {preview?.shortFirstWeek && (
          <p className="prep-note">Starting after a Monday adds a short first week, so your {preview.timelineWeeks} weeks stay whole.</p>
        )}
      </div>

      <div className="setup-step">
        <h2 className="setup-q">How much time do you have on a usual day?</h2>
        <div className="setup-time-row">
          <span className="setup-time-label">Weekdays</span>
          <Chips value={weekday} options={WEEKDAY_TIMES} label="Weekday time" render={minutes} onPick={(v) => { setTimeTouched(true); setWeekday(v); }} />
        </div>
        <div className="setup-time-row">
          <span className="setup-time-label">Weekend days</span>
          <Chips value={weekend} options={WEEKEND_TIMES} label="Weekend time" render={minutes} onPick={(v) => { setTimeTouched(true); setWeekend(v); }} />
        </div>
        <p className="prep-note">About {minutes(weekly)} a week. Fridays stay free for catching up, so a missed evening never piles up.</p>
        <div className="setup-time-row">
          <span className="setup-time-label">Study days a week</span>
          <Chips value={studyDays} options={[3, 4, 5, 6]} label="Study days a week" render={(v) => String(v)} onPick={setStudyDays} />
        </div>
        <p className="prep-note">Your weekly goal. Weeks that meet it count toward your rhythm; there is no daily streak to break.</p>
      </div>

      <div className="setup-step">
        <h2 className="setup-q">
          Where are you now? <span className="setup-optional">Optional</span>
        </h2>
        {TRACKS.map((t) => (
          <div key={t.id} className="setup-time-row">
            <span className="setup-time-label">{t.label}</span>
            <Chips
              value={levels[t.id] ?? "rusty"}
              options={LEVELS.map((l) => l.id)}
              label={`${t.label} level`}
              render={(v) => LEVELS.find((l) => l.id === v)?.label ?? v}
              onPick={(v) => setLevels((cur) => ({ ...cur, [t.id]: v }))}
            />
          </div>
        ))}
        <p className="prep-note">Comfortable skips that track's basics (they stay in the Library), so the time goes to what you need.</p>
      </div>

      <details className="setup-more">
        <summary>Target level and language</summary>
        <div className="prep-form">
          <label>
            <span>Target level</span>
            <select value={level} onChange={(e) => setLevel(e.target.value as PrepPlan["level"])}>
              <option value="sde1">SDE-1</option>
              <option value="sde2-senior">SDE-2 / Senior</option>
              <option value="staff">Staff</option>
            </select>
          </label>
          <label>
            <span>Main language</span>
            <select value={language} onChange={(e) => setLanguage(e.target.value as PrepPlan["language"])}>
              <option value="python">Python</option>
              <option value="java">Java</option>
            </select>
          </label>
        </div>
        <p className="prep-note">LLD concurrency tasks use Java whatever you pick here, with the Python version beside it.</p>
      </details>

      <div className="setup-preview" aria-live="polite">
        {preview ? (
          <>
            <div className="setup-preview-head">
              <strong>
                Your {preview.timelineWeeks}-week plan
              </strong>
              <span>
                {day(preview.startDate)} to {day(preview.endDate)}
              </span>
            </div>
            <ul className="setup-preview-counts">
              {countsLine(preview.includes).map((l) => (
                <li key={l}>{l}</li>
              ))}
            </ul>
            {!preview.fits && (
              <p className="setup-preview-warn">
                The essentials need about {minutes(preview.weekdayMinutesNeeded)} on a weekday at this length. You can start anyway and
                go at your pace, or pick a longer timeline.
              </p>
            )}
            {preview.skipped.minutes > 0 && (
              <p className="prep-note">Skipping {minutes(preview.skipped.minutes)} of basics you are comfortable with.</p>
            )}
            {preview.leftOutItems.length > 0 ? (
              <details className="setup-leftout">
                <summary>What this timeline leaves out ({minutes(preview.leftOut.minutes)})</summary>
                <p className="prep-note">Everything here stays in the Library. Add time or weeks and it comes back into the plan.</p>
                <ul>
                  {preview.leftOutItems.map((i) => (
                    <li key={`${i.kind}-${i.id}`}>
                      <span className="setup-track">{i.track === "practice" ? "Practice" : i.track.toUpperCase()}</span> {leftOutLine(i)}
                    </li>
                  ))}
                </ul>
              </details>
            ) : (
              <p className="prep-note">Nothing left out: the whole syllabus fits.</p>
            )}
          </>
        ) : (
          <p className="prep-note">Working out what fits…</p>
        )}
      </div>

      {error && <p className="prep-error">{error}</p>}
      <div className="learn-next-actions">
        <button className="btn-primary learn-next-btn" onClick={save} disabled={busy}>
          {current ? "Save changes" : "Start the plan"}
        </button>
        {onCancel && (
          <button className="btn-secondary" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        )}
      </div>
    </section>
  );
};
