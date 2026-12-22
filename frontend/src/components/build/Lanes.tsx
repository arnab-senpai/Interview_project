import { motion } from "framer-motion";
import { BellRing } from "lucide-react";
import type { Lane, LaneItem } from "../../api/build";

const MEANING: Record<LaneItem["state"], string> = { plain: "", hot: "in use now", good: "safe", bad: "lost", wrong: "wrong", risk: "at risk", gone: "gone" };

/** Rows of small cards: the places something can be, or the pages of each file. */
export function Lanes({ lanes, group }: { lanes: Lane[]; group: string }) {
  return (
    <div className="bt-lanes">
      {lanes.map((lane) => (
        <div key={lane.title} className="bt-lane" data-good={!!lane.good}>
          <div className="bt-lane-name">
            <strong>{lane.title}</strong>
            {lane.sub && <span>{lane.sub}</span>}
          </div>
          <div className="bt-orders">
            {lane.items.map((it, i) => {
              const pages = lane.items.some((x) => x.lines.length > 1);
              const label = `${it.lines.join(", ")}${it.bell ? ", customer told" : ""}${MEANING[it.state] ? `: ${MEANING[it.state]}` : ""}`;
              const body = (
                <>
                  {it.lines.length === 1 ? it.lines[0] : it.lines.map((l, n) => <span key={n}>{l}</span>)}
                  {it.bell && <BellRing size={11} aria-hidden />}
                </>
              );
              const shared = { className: "bt-order", "data-state": it.state, "data-page": pages, role: "img", "aria-label": label, title: label };
              return it.id ? (
                <motion.span layoutId={`${group}-${it.id}`} key={it.id} {...shared}>
                  {body}
                </motion.span>
              ) : (
                <span key={i} {...shared}>
                  {body}
                </span>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
