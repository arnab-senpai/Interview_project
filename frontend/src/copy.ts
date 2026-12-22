/**
 * Learner-facing words in one place. Name things by what the learner does, not by how we built them:
 * no algorithm names (SM-2), no auth details, no internal layer numbers.
 */

/** Content levels are written Junior / Mid / Senior / Staff; learners see three plain words. */
export function levelLabel(level?: string | null): string {
  const l = (level ?? "").toLowerCase();
  if (!l) return "";
  if (l.startsWith("junior") || l.startsWith("beginner")) return "Beginner";
  if (l.startsWith("mid") || l.startsWith("intermediate")) return "Intermediate";
  if (l.startsWith("senior") || l.startsWith("staff") || l.startsWith("principal") || l.startsWith("advanced")) return "Advanced";
  return level ?? "";
}

/** Chapter layers: what the learner is doing in that part of the chapter. */
export const LAYER_LABELS: Record<string, string> = {
  understand: "Learn it",
  apply: "Use it",
  defend: "Explain it",
  practice: "Practise",
  cheatSheet: "Reference",
};

export const NAV = {
  today: "Today",
  plan: "Plan",
  practice: "Practice",
  build: "Build",
  library: "Library",
  notes: "Notes",
  feedback: "Feedback",
} as const;

/** The plan's shelves and the Engineer's shelf; the Failure lab sits apart, under "Extras". */
export const LIBRARY_EXTRAS = ["lab"] as const;

export const LIBRARY_TABS = {
  dsa: "DSA patterns",
  lld: "LLD",
  hld: "HLD",
  designs: "Designs",
  shelf: "Engineer's shelf",
  lab: "Failure lab",
} as const;

export const PREVIEW_NOTE = "This chapter still uses the older lesson page.";

/** Engineer's shelf: what kind of outside reading an entry points to. */
export const SHELF_TYPES = {
  paper: { label: "Paper", plural: "Papers" },
  article: { label: "Engineering blog", plural: "Engineering blogs" },
  postmortem: { label: "Postmortem", plural: "Postmortems" },
  reference: { label: "Reference", plural: "References" },
} as const;
