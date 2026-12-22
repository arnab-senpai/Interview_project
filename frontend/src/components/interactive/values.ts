import type { Value } from "../../api/interactive";

/** Inside a list, a string of signs such as "[" needs its quotes to be readable. */
const inList = (v: Value): string => (typeof v === "string" && /^[^\p{L}\p{N}]/u.test(v) ? `"${v}"` : text(v));

/** A Python value, as Python would write it (plain strings without quotes). */
export const text = (v: Value | undefined): string =>
  v === undefined
    ? "–"
    : v === null
      ? "None"
      : v === true
        ? "True"
        : v === false
          ? "False"
          : v === "inf"
            ? "∞"
            : v === "-inf"
              ? "−∞"
              : Array.isArray(v)
                ? `[${v.map(inList).join(", ")}]`
                : typeof v === "object"
                  ? `{${Object.entries(v).map(([k, x]) => `${k}: ${text(x)}`).join(", ")}}`
                  : String(v);
