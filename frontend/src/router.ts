import { useCallback, useEffect, useState } from "react";

/**
 * A small History API router. The backend already serves index.html for unknown paths,
 * so every screen gets a real URL: refresh keeps your place, Back works, steps can be shared.
 *
 *   /, /today                      today's study session (home): continue, warm up, learn, practise, wrap up
 *   /plan                          the 12-week map, one week's tasks, readiness by track
 *   /practice                      re-solves, review cards, drills, mocks and the mistake journal
 *   /plan/guide/:id                a pattern primer, LLD chapter or LLD problem
 *   /plan/design/:id               a timed HLD design write-up
 *   /plan/drill[/:taskId]          a pattern recognition drill (for a plan task, or up to this week)
 *   /plan/mistakes                 the mistake journal
 *   /plan/mock/:id                 a mock interview
 *   /learn                         the HLD path (shown under Library)
 *   /learn/:topicId[/:stepKey]     a chapter, optionally at one step
 *   /welcome                       the three onboarding questions
 *   /check/:stageId                "I already know this": the stage test-out
 *   /drill/:topicId                a five-minute refresher on one chapter
 *   /review[/all]                  due cards, or every card and quiz (?topic= filters to one chapter)
 *   /library[/:tab]                dsa | lld | topics | designs | reading | playground (hld goes to /learn)
 *   /library/designs/:id           one guided design (case study)
 *   /library/playground/:lessonId  the simulator on one lesson
 *   /notes, /feedback
 */
export type LibraryTab = "dsa" | "lld" | "topics" | "designs" | "reading" | "playground";

export type Route =
  | { name: "today" }
  | { name: "plan" }
  | { name: "practice" }
  | { name: "guide"; id: string }
  | { name: "design"; id: string }
  | { name: "patternDrill"; taskId?: string }
  | { name: "mistakes" }
  | { name: "mock"; id: string }
  | { name: "learn" }
  | { name: "chapter"; topicId: string; stepKey?: string }
  | { name: "welcome" }
  | { name: "check"; stageId: string }
  | { name: "drill"; topicId: string }
  | { name: "review"; topicId?: string; all?: boolean }
  | { name: "library"; tab: LibraryTab; id?: string }
  | { name: "notes" }
  | { name: "feedback" };

const LIBRARY_TABS: LibraryTab[] = ["dsa", "lld", "topics", "designs", "reading", "playground"];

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
      if (a === "mock" && b) return { name: "mock", id: b };
      return { name: "plan" };
    case "learn":
      return a ? { name: "chapter", topicId: a, stepKey: b } : { name: "learn" };
    case "review": {
      const topicId = new URLSearchParams(search).get("topic") ?? undefined;
      return { name: "review", topicId, all: a === "all" };
    }
    case "library": {
      if (a === "hld") return { name: "learn" };
      const tab = (LIBRARY_TABS as string[]).includes(a ?? "") ? (a as LibraryTab) : "dsa";
      return { name: "library", tab, id: b };
    }
    case "welcome":
      return { name: "welcome" };
    case "check":
      return a ? { name: "check", stageId: a } : { name: "learn" };
    case "drill":
      return a ? { name: "drill", topicId: a } : { name: "learn" };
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
      return "/plan";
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
    case "learn":
      return "/learn";
    case "chapter":
      return `/learn/${enc(r.topicId)}${r.stepKey ? `/${enc(r.stepKey)}` : ""}`;
    case "review":
      return `/review${r.all ? "/all" : ""}${r.topicId ? `?topic=${enc(r.topicId)}` : ""}`;
    case "welcome":
      return "/welcome";
    case "check":
      return `/check/${enc(r.stageId)}`;
    case "drill":
      return `/drill/${enc(r.topicId)}`;
    case "library":
      return `/library/${r.tab}${r.id ? `/${enc(r.id)}` : ""}`;
    case "notes":
      return "/notes";
    case "feedback":
      return "/feedback";
  }
}

export type NavKey = "today" | "plan" | "practice" | "library" | "notes" | "feedback";

/** The tab a route belongs to, for the top navigation. */
export function navKey(r: Route): NavKey {
  switch (r.name) {
    case "today":
    case "guide":
      return "today";
    case "plan":
    case "welcome":
      return "plan";
    case "practice":
    case "review":
    case "patternDrill":
    case "mistakes":
    case "mock":
    case "design":
    case "check":
    case "drill":
      return "practice";
    case "learn":
    case "chapter":
    case "library":
      return "library";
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
