import { fetchJson } from "./client";
import type { Drill, DrillListItem, LabRunIn } from "../lab/types";

export interface LabRun extends LabRunIn {
  id: string;
  drillId: string;
  at: string;
}

export interface LabSummary {
  runs: number;
  solved: boolean;
  bestSec: number | null;
}

export const labApi = {
  drills: () => fetchJson<{ drills: DrillListItem[] }>("/api/lab/drills"),
  drill: (id: string) => fetchJson<{ drill: Drill; runs: LabRun[] } & LabSummary>(`/api/lab/drills/${encodeURIComponent(id)}`),
  saveRun: (id: string, run: LabRunIn) =>
    fetchJson<{ runs: LabRun[] } & LabSummary>(`/api/lab/drills/${encodeURIComponent(id)}/runs`, {
      method: "POST",
      body: JSON.stringify(run),
    }),
};
