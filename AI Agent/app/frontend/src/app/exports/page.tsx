"use client";

import { useEffect, useState } from "react";
import { api, ApiError, type AnalysisResponse, type ExportResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import { getLatestAnalysis, subscribeLatestAnalysis } from "@/lib/analysisStore";

export default function ExportsPage() {
  const [latest, setLatest] = useState<AnalysisResponse | null>(() => getLatestAnalysis());
  const [analysisId, setAnalysisId] = useState(() => getLatestAnalysis()?.id ?? "");
  const [humanReviewed, setHumanReviewed] = useState(false);
  const [exportResult, setExportResult] = useState<ExportResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const guard = useGovernanceGuard();

  useEffect(
    () =>
      subscribeLatestAnalysis(() => {
        const a = getLatestAnalysis();
        setLatest(a);
        if (a) setAnalysisId((prev) => prev || a.id);
      }),
    []
  );

  async function doExport(e: React.FormEvent) {
    e.preventDefault();
    if (!analysisId.trim()) {
      setError("An analysis id is required.");
      return;
    }
    if (!humanReviewed) {
      setError("This export requires human review acknowledgement before it can be created.");
      return;
    }
    setLoading(true);
    setError(null);
    setExportResult(null);
    try {
      const res = await api.exports.create({ analysis_id: analysisId.trim(), human_reviewed: humanReviewed });
      setExportResult(res);
    } catch (err) {
      if (!guard(err)) {
        if (err instanceof ApiError && err.status === 428) {
          setError("This export requires human review acknowledgement -- tick the checkbox above before exporting.");
        } else if (err instanceof ApiError && err.errorCode === "analysis_not_found") {
          setError(`Analysis "${analysisId}" was not found in this session. Run an analysis first, or check the id.`);
        } else {
          setError(err instanceof ApiError ? err.message : "Export failed.");
        }
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Reports &amp; Exports</h2>
      <p className="mt-1 text-sm text-slate-600">
        Export a KPI report for a completed analysis. CLAUDE.md requires human review before any export is used for
        audit, tax, investment, lending, regulatory filing, public reporting, covenant compliance or material
        management decisions -- the checkbox below is that acknowledgement and the export button stays disabled
        until it is checked.
      </p>

      <form onSubmit={doExport} className="mt-4 space-y-4 rounded-lg border border-slate-200 bg-white p-4">
        <div>
          <label htmlFor="analysis-id" className="block text-xs font-medium text-slate-600">
            Analysis id *
          </label>
          <input
            id="analysis-id"
            value={analysisId}
            onChange={(e) => setAnalysisId(e.target.value)}
            placeholder="Run an analysis on the KPI Analysis page to get an id"
            className="mt-1 w-96 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
          {latest && (
            <p className="mt-1 text-xs text-slate-500">
              Latest analysis in this session: {latest.id} (period {latest.period}, validation{" "}
              {latest.validation_status})
            </p>
          )}
        </div>

        <div className="flex items-start gap-2">
          <input
            id="human-reviewed"
            type="checkbox"
            checked={humanReviewed}
            onChange={(e) => setHumanReviewed(e.target.checked)}
            className="mt-1 h-4 w-4 rounded border-slate-300 text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
          <label htmlFor="human-reviewed" className="text-sm text-slate-800">
            I confirm a qualified human has reviewed this analysis and its evidence before this export is produced or
            used.
          </label>
        </div>

        <button
          type="submit"
          disabled={loading || !humanReviewed || !analysisId.trim()}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          {loading ? "Exporting…" : "Create export"}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      {exportResult && (
        <div className="mt-4 rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          <p className="font-medium">Export created: {exportResult.filename}</p>
          <a
            href={api.exports.downloadHref(exportResult.download_url)}
            className="mt-2 inline-block rounded-md bg-emerald-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-emerald-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-900"
          >
            Download {exportResult.filename}
          </a>
        </div>
      )}
    </div>
  );
}
