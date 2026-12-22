import { useCallback, useEffect, useState } from "react";

/**
 * A small History API router. The backend already serves index.html for unknown paths,
 * so every screen gets a real URL: refresh keeps your place, Back works, steps can be shared.
 *
 *   /, /today                      today's study session (home): continue, warm up, learn, practise, wrap up
 *   /plan[/edit]                   the 12-week map, one week's tasks, readiness by track (or the plan editor)
 *   /practice                      re-solves, review cards, drills, mocks and the mistake journal
 *   /plan/guide/:id                a pattern primer, LLD chapter or LLD problem
 *   /plan/design/:id               a timed HLD design write-up
 *   /plan/drill[/:taskId]          a pattern recognition drill (for a plan task, or up to this week)
 *   /plan/mistakes                 the mistake journal
 *   /plan/mock/:id                 a mock interview
 *   /plan/stories                  the story bank for behavioural rounds
 *   /plan/machine/:id              a 90-minute machine coding build
 *   /plan/repair/:id               a broken project to download and repair
 *   /plan/check/:id                a baseline or checkpoint on its own clock
 *   /learn                         the plan's HLD topics, layer by layer (shown under Library)
 *   /learn/:topicId[/:stepKey]     a chapter, optionally at one step
 *   /welcome, /check/*, /drill/*   the retired guided flow: they open Plan or Practice
 *   /review[/all]                  due cards, or every card and quiz (?topic= filters to one chapter)
<<<<<<< Updated upstream
 *   /library[/:tab]                dsa | lld | designs (hld and the old topics shelf go to /learn)
 *   /library/shelf                 every outside reading with our briefs (no tab; Build modules and chapters link to single ones)
=======
 *   /library[/:tab]                dsa | lld | cs | designs | shelf, plus the lab extra (hld and the old topics shelf go to /learn)
 *   /library/shelf                 the Engineer's shelf: outside papers, articles and postmortems with our briefs
>>>>>>> Stashed changes
 *   /library/ddia                  the six DDIA chapter summaries that used to be the Reading list (/library/reading opens the shelf)
 *   /library/designs/:id           one guided design (case study)
 *   /library/lab/:drillId          one incident drill (no tab; Build modules link to them)
 *   /library/playground/:lessonId  the old scene viewer on one lesson (still opened from Preview chapters; no tab)
 *   /build                         the Build course: one system, built, broken and improved module by module
 *   /build/:moduleId[/:step]       one module, at its ticket, a sprint, the decision or the work questions
 *   /notes, /feedback
 */
export type LibraryTab = "dsa" | "lld" | "cs" | "designs" | "shelf" | "ddia" | "lab" | "playground";

export type Route =
  | { name: "today" }
  | { name: "plan"; edit?: boolean }
  | { name: "practice" }
  | { name: "guide"; id: string }
  | { name: "design"; id: string }
  | { name: "patternDrill"; taskId?: string }
  | { name: "mistakes" }
  | { name: "mock"; id: string }
  | { name: "check"; id: string }
  | { name: "stories" }
  | { name: "machine"; id: string }
  | { name: "repair"; id: string }
  | { name: "learn" }
  | { name: "chapter"; topicId: string; stepKey?: string }
  | { name: "review"; topicId?: string; all?: boolean }
  | { name: "library"; tab: LibraryTab; id?: string }
  | { name: "build"; moduleId?: string; step?: string }
  | { name: "notes" }
  | { name: "feedback" };

const LIBRARY_TABS: LibraryTab[] = ["dsa", "lld", "cs", "designs", "shelf", "ddia", "lab", "playground"];

export function parseRoute(pathname: string, search = ""): Route {
  const parts = pathname.split("/").filter(Boolean).map(decodeURIComponent);
  const [head, a, b] = parts;
  switch (head) {
    case undefined:
    case "today":
      return { name: "today" };
    case "practice":
      return { name: "practice" };
    case "plan":
      if (a === "guide" && b) return { name: "guide", id: b };
      if (a === "design" && b) return { name: "design", id: b };
      if (a === "drill") return { name: "patternDrill", taskId: b };
      if (a === "mistakes") return { name: "mistakes" };
      if (a === "edit") return { name: "plan", edit: true };
      if (a === "mock" && b) return { name: "mock", id: b };
      if (a === "machine" && b) return { name: "machine", id: b };
      if (a === "repair" && b) return { name: "repair", id: b };
      if (a === "stories") return { name: "stories" };
      if (a === "check" && b) return { name: "check", id: b };
      return { name: "plan" };
    case "learn":
      return a ? { name: "chapter", topicId: a, stepKey: b } : { name: "learn" };
    case "review": {
      const topicId = new URLSearchParams(search).get("topic") ?? undefined;
      return { name: "review", topicId, all: a === "all" };
    }
    case "library": {
      if (a === "hld" || a === "topics") return { name: "learn" };
      if (a === "reading") return { name: "library", tab: "shelf" };
      const tab = (LIBRARY_TABS as string[]).includes(a ?? "") ? (a as LibraryTab) : "dsa";
      return { name: "library", tab, id: b };
    }
    case "build":
      return { name: "build", moduleId: a, step: b };
    case "welcome":
      return { name: "plan" };
    case "check":
    case "drill":
      return { name: "practice" };
    case "notes":
      return { name: "notes" };
    case "feedback":
      return { name: "feedback" };
    default:
      return { name: "today" };
  }
}

export function routeToPath(r: Route): string {
  const enc = encodeURIComponent;
  switch (r.name) {
    case "today":
      return "/today";
    case "practice":
      return "/practice";
    case "plan":
      return r.edit ? "/plan/edit" : "/plan";
    case "guide":
      return `/plan/guide/${enc(r.id)}`;
    case "design":
      return `/plan/design/${enc(r.id)}`;
    case "patternDrill":
      return r.taskId ? `/plan/drill/${enc(r.taskId)}` : "/plan/drill";
    case "mistakes":
      return "/plan/mistakes";
    case "mock":
      return `/plan/mock/${enc(r.id)}`;
    case "machine":
      return `/plan/machine/${encodeURIComponent(r.id)}`;
    case "repair":
      return `/plan/repair/${enc(r.id)}`;
    case "stories":
      return "/plan/stories";
    case "check":
      return `/plan/check/${enc(r.id)}`;
    case "learn":
      return "/learn";
    case "chapter":
      return `/learn/${enc(r.topicId)}${r.stepKey ? `/${enc(r.stepKey)}` : ""}`;
    case "review":
      return `/review${r.all ? "/all" : ""}${r.topicId ? `?topic=${enc(r.topicId)}` : ""}`;
    case "library":
      return `/library/${r.tab}${r.id ? `/${enc(r.id)}` : ""}`;
    case "build":
      return `/build${r.moduleId ? `/${enc(r.moduleId)}${r.step ? `/${enc(r.step)}` : ""}` : ""}`;
    case "notes":
      return "/notes";
    case "feedback":
      return "/feedback";
  }
}

export type NavKey = "today" | "plan" | "practice" | "build" | "library" | "notes" | "feedback";

/** The tab a route belongs to, for the top navigation. */
export function navKey(r: Route): NavKey {
  switch (r.name) {
    case "today":
      return "today";
    // A primer or LLD page opened by URL belongs to the plan; opened from a tab, that tab stays highlighted (App).
    case "plan":
    case "guide":
      return "plan";
    case "practice":
    case "review":
    case "patternDrill":
    case "mistakes":
    case "mock":
    case "machine":
    case "repair":
    case "stories":
    case "check":
    case "design":
      return "practice";
    case "learn":
    case "chapter":
    case "library":
      return "library";
    case "build":
    case "notes":
    case "feedback":
      return r.name;
  }
}

export function useRoute(): [Route, (r: Route, opts?: { replace?: boolean }) => void] {
  const read = () => parseRoute(window.location.pathname, window.location.search);
  const [route, setRoute] = useState<Route>(read);

  useEffect(() => {
    const onPop = () => setRoute(read());
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const navigate = useCallback((r: Route, opts?: { replace?: boolean }) => {
    const path = routeToPath(r);
    const current = window.location.pathname + window.location.search;
    if (path !== current) {
      if (opts?.replace) window.history.replaceState(null, "", path);
      else window.history.pushState(null, "", path);
    }
    setRoute(r);
  }, []);

  return [route, navigate];
}
