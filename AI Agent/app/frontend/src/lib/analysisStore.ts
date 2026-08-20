// Lightweight persistence for "the most recently run analysis", shared
// across the KPI, Data Quality, Profitability and Reports & Exports pages so
// a user doesn't have to re-run /api/analysis when navigating between them.
// This is UI convenience only -- every page still shows the analysis id,
// period and validation status it is displaying so nothing is presented
// without its provenance.

import type { AnalysisResponse } from "@/lib/api";

const KEY = "gfa_latest_analysis";
const EVENT = "gfa_latest_analysis_changed";

export function getLatestAnalysis(): AnalysisResponse | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AnalysisResponse;
  } catch {
    return null;
  }
}

export function setLatestAnalysis(analysis: AnalysisResponse): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(KEY, JSON.stringify(analysis));
  window.dispatchEvent(new Event(EVENT));
}

export function subscribeLatestAnalysis(cb: () => void): () => void {
  if (typeof window === "undefined") return () => {};
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}
