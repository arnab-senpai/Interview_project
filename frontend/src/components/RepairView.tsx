import React, { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, Clock, Download, Timer } from "lucide-react";
import { prepApi, type RepairBug, type RepairOverview, type RepairRun } from "../api/prep";
import { renderMarkdown } from "../utils/markdown";
import { clock } from "./MockParts";
import { day } from "./PrepParts";

function saveFile(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** A broken project: download it, repair it on your own computer against the clock, then hidden tests and every bug explained. */
export const RepairView: React.FC<{ projectId: string; onBack: () => void; onOpenGuide: (id: string) => void }> = ({ projectId, onBack, onOpenGuide }) => {
  const [project, setProject] = useState<RepairOverview | null>(null);
  const [run, setRun] = useState<RepairRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const p = await prepApi.repair(projectId);
      const open = p.runs.find((r) => !r.finished) ?? p.runs[0];
      setRun(open ? await prepApi.repairRun(open.id) : null);
      setProject(p);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [projectId]);
  useEffect(() => {
    void load();
  }, [load]);

  if (!project) return <div className="learn-home">{error ? <p className="prep-error">{error}</p> : <div className="learn-loading">Loading…</div>}</div>;

  const attempt = async (action: () => Promise<void>) => {
    setError(null);
    try {
      await action();
    } catch (e) {
      setError((e as Error).message);
    }
  };
  const download = () => attempt(async () => saveFile(await prepApi.repairZip(projectId), `${projectId}.zip`));
  const start = () =>
    attempt(async () => {
      const zip = await prepApi.repairZip(projectId); // first, so a failed download never starts the clock
      setRun(await prepApi.startRepair(projectId));
      saveFile(zip, `${projectId}.zip`);
    });

  return (
    <div className="learn-home guide">
      <article className="guide-article mock">
        <button className="link-btn guide-back" onClick={onBack}>
          <ArrowLeft size={14} aria-hidden /> Back
        </button>
        <div className="learn-kicker">
          Repair a project
          <span className="prep-dates">
            <Clock size={12} aria-hidden /> {project.minutes} min, then a walkthrough
          </span>
        </div>
        <h1 className="guide-title">{project.title}</h1>
        <p className="guide-summary">{project.summary}</p>
        {error && <p className="prep-error">{error}</p>}
        {!run ? (
          <section className="writeup-rules">
            <h2>How this works</h2>
            <ol>
              <li>You download a small Python project. {project.failingCount} of its tests fail, and one feature is unfinished.</li>
              <li>Work in your own editor, on your own computer. Use your own coding assistant if you have one, as in the rounds that allow it.</li>
              <li>The {project.minutes}-minute clock starts with the download, and it does not stop if you leave this page.</li>
              <li>When you stop the clock you get hidden tests, and an explanation of every bug.</li>
            </ol>
            <p className="today-note">
              You need Python 3.10 or later, and nothing else.{" "}
              <button className="link-btn" onClick={() => onOpenGuide("repair-unknown-code")}>
                Read the lesson first
              </button>{" "}
              if you have not done this before.
            </p>
            <button className="btn-primary" onClick={() => void start()}>
              <Download size={15} aria-hidden /> Download and start the {project.minutes}-minute clock
            </button>
          </section>
        ) : !run.stopped ? (
          <Working run={run} onDownload={() => void download()} onStop={(s) => void attempt(async () => setRun(await prepApi.stopRepair(run.id, s)))} />
        ) : (
          <Walkthrough key={run.id} run={run} onRun={setRun} onAgain={() => void start()} />
        )}
      </article>
    </div>
  );
};

function Working({ run, onDownload, onStop }: { run: RepairRun; onDownload: () => void; onStop: (seconds: number) => void }) {
  const [now, setNow] = useState(Date.now());
  const [asking, setAsking] = useState(false);
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);
  const used = Math.min(86400, Math.max(0, Math.floor((now - new Date(run.startedAt).getTime()) / 1000)));
  const left = run.minutes * 60 - used;
  return (
    <>
      <p className="mc-clock" data-over={left < 0} role="timer" aria-live="off">
        <Timer size={15} aria-hidden /> {clock(left)} <small>{left >= 0 ? "left" : "over time"}</small>
      </p>
      <div className="guide-body">
        <ol>
          <li>
            Unpack {run.projectId}.zip and open the folder in your editor.{" "}
            <button className="link-btn" onClick={onDownload}>
              Download it again
            </button>
          </li>
          <li>
            Run <code>python -m unittest</code> in that folder, and write down which tests fail. On some computers the command is <code>python3</code>.
          </li>
          <li>Work through the tickets. Before each change, say the cause in one sentence.</li>
        </ol>
        <h2>Open tickets</h2>
        {renderMarkdown(run.tickets)}
      </div>
      {asking ? (
        <div className="mc-note" role="alertdialog" aria-label="Stop the clock">
          <p>After this you see every bug and its cause. There is no way back to the clock.</p>
          <button className="btn-primary ex-btn" onClick={() => onStop(used)}>
            Stop now
          </button>
          <button className="btn-secondary ex-btn" onClick={() => setAsking(false)}>
            Keep working
          </button>
        </div>
      ) : (
        <button className="btn-primary repair-btn" onClick={() => setAsking(true)}>
          I am done, show the hidden tests
        </button>
      )}
    </>
  );
}

function Walkthrough({ run, onRun, onAgain }: { run: RepairRun; onRun: (r: RepairRun) => void; onAgain: () => void }) {
  const bugs = run.bugs ?? [];
  const [fixed, setFixed] = useState<string[]>(run.result?.fixed ?? []);
  const [brokeOther, setBrokeOther] = useState<boolean | null>(run.result ? run.result.brokeOther : null);
  const [note, setNote] = useState(run.result?.note ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const top = useRef<HTMLParagraphElement>(null);
  const seconds = run.seconds ?? 0;
  const over = seconds - run.minutes * 60;

  const save = async () => {
    setBusy(true);
    try {
      onRun(await prepApi.finishRepair(run.id, { fixed, brokeOther: !!brokeOther, note }));
      top.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy(false);
  };

  return (
    <>
      <p ref={top}>
        {run.result
          ? `On ${day(run.startedOn)} you fixed ${run.result.fixed.length} of ${bugs.length} in ${clock(seconds)}`
          : `You stopped after ${clock(seconds)}`}
        {over > 0 ? `, ${clock(over)} over` : ""}.{run.confidence && <> Counts as <strong>{run.confidence}</strong> in your plan.</>}
      </p>
      <div className="guide-body">
        <h2>Run the hidden tests</h2>
        <p>
          Put this file in the project's <code>tests</code> folder and run <code>python -m unittest</code> again.
        </p>
      </div>
      <button className="btn-secondary repair-btn" onClick={() => saveFile(new Blob([run.hidden ?? ""], { type: "text/x-python" }), "test_hidden.py")}>
        <Download size={15} aria-hidden /> Download test_hidden.py
      </button>

      <div className="guide-body">
        <h2>What was broken</h2>
        {!run.finished && <p>Tick a bug when all of its tests pass. Read the explanations of the ones you fixed too, because the cause may be a different one from yours.</p>}
      </div>
      {bugs.map((b) => (
        <Bug
          key={b.id}
          bug={b}
          fixed={fixed.includes(b.id)}
          locked={run.finished}
          onFixed={(on) => setFixed(on ? [...fixed, b.id] : fixed.filter((x) => x !== b.id))}
        />
      ))}

      <details className="repair-fix">
        <summary>One way to fix all of it</summary>
        {run.diffs?.map((d) => (
          <figure key={d.file}>
            <figcaption>{d.file}</figcaption>
            <Diff text={d.diff} />
          </figure>
        ))}
      </details>

      {run.finished ? (
        <>
          {run.result?.note && <p className="guide-tip">Next time, you wrote: {run.result.note}</p>}
          <button className="btn-secondary repair-btn" onClick={onAgain}>
            Download it again with a new clock
          </button>
        </>
      ) : (
        <div className="check-finish">
          <fieldset className="repair-other">
            <legend>Does everything that passed before still pass?</legend>
            {[false, true].map((broke) => (
              <label key={String(broke)}>
                <input type="radio" name="broke-other" checked={brokeOther === broke} onChange={() => setBrokeOther(broke)} /> {broke ? "No, I broke something" : "Yes"}
              </label>
            ))}
          </fieldset>
          <label className="writeup-part-title" htmlFor="repair-note">
            One thing to do differently next time (optional)
          </label>
          <textarea id="repair-note" className="writeup-text" rows={2} maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} />
          <div className="mock-save">
            <button className="btn-primary" disabled={brokeOther === null || busy} onClick={() => void save()}>
              {busy ? "Saving…" : `Save: ${fixed.length} of ${bugs.length} fixed`}
            </button>
            {brokeOther === null && <span className="prep-task-min">Answer the question above to save</span>}
            {error && <span className="prep-error">{error}</span>}
          </div>
        </div>
      )}
    </>
  );
}

function Bug({ bug, fixed, locked, onFixed }: { bug: RepairBug; fixed: boolean; locked: boolean; onFixed: (on: boolean) => void }) {
  const rows: Array<[string, string]> = [
    ["The cause", bug.cause],
    ["How to find it", bug.find],
    ["The fix", bug.fix],
    ["A fix that only looks right", bug.trap],
    ["What to ask an assistant", bug.ask],
  ];
  return (
    <section className="repair-bug" aria-label={bug.title}>
      <label className="writeup-tick" data-on={fixed}>
        <input type="checkbox" checked={fixed} disabled={locked} onChange={(e) => onFixed(e.target.checked)} />
        <span>
          <strong>{bug.title}</strong>
          <br />
          <code>{bug.file}</code>
        </span>
      </label>
      <details>
        <summary>Its tests, the cause and the fix</summary>
        <ul className="repair-tests">
          {bug.tests.map((t) => (
            <li key={t}>
              <code>{t}</code>
            </li>
          ))}
        </ul>
        <dl>
          {rows.map(([k, v]) => (
            <React.Fragment key={k}>
              <dt>{k}</dt>
              <dd>{renderMarkdown(v)}</dd>
            </React.Fragment>
          ))}
        </dl>
      </details>
    </section>
  );
}

function Diff({ text }: { text: string }) {
  return (
    <pre className="repair-diff">
      {text.split("\n").map((line, n) => (
        <span key={n} data-kind={line.startsWith("+") ? "add" : line.startsWith("-") ? "cut" : line.startsWith("@@") ? "gap" : undefined}>
          {line.startsWith("@@") ? "…" : line || " "}
        </span>
      ))}
    </pre>
  );
}
