"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import type { AnalysisResponse, ReconciliationResponse } from "@/lib/api";
import { getLatestAnalysis, subscribeLatestAnalysis } from "@/lib/analysisStore";
import StatusBadge from "@/components/StatusBadge";
import EvidenceDrawer, { type EvidenceContent } from "@/components/EvidenceDrawer";

export default function DataQualityPage() {
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(() => getLatestAnalysis());
  const [drawerContent, setDrawerContent] = useState<EvidenceContent | null>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => subscribeLatestAnalysis(() => setAnalysis(getLatestAnalysis())), []);

  function showSource(check: ReconciliationResponse) {
    setDrawerContent({
      title: check.name,
      formula: null,
      sources: check.sources ?? [],
      why: check.detail,
      missing: check.difference ? [`Difference: ${check.difference}`] : [],
    });
    setOpen(true);
  }

  if (!analysis) {
    return (
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Data Quality</h2>
        <p className="mt-2 text-sm text-slate-600">
          No analysis has been run yet in this session, so there are no gate results or reconciliation checks to
          show. Run a period analysis first.
        </p>
        <Link
          href="/kpis"
          className="mt-4 inline-block rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          Go to KPI Analysis
        </Link>
      </div>
    );
  }

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Data Quality</h2>
      <p className="mt-1 text-sm text-slate-600">
        Gate results and reconciliation checks from the most recent analysis (id {analysis.id}, period{" "}
        {analysis.period}
        {analysis.entity ? `, ${analysis.entity}` : ""}).
      </p>
      <div className="mt-2">
        <StatusBadge status={analysis.validation_status} />
      </div>

      <h3 className="mt-6 text-sm font-semibold text-slate-900">Validation gates</h3>
      <ul className="mt-3 space-y-2">
        {analysis.gate_results.map((g, i) => (
          <li key={i} className="rounded-md border border-slate-200 bg-white p-3">
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-medium text-slate-900">{g.gate}</p>
              <StatusBadge status={g.status} />
            </div>
            {g.reasons.length > 0 && (
              <ul className="mt-2 list-inside list-disc text-xs text-slate-600">
                {g.reasons.map((r, j) => (
                  <li key={j}>{r}</li>
                ))}
              </ul>
            )}
          </li>
        ))}
        {analysis.gate_results.length === 0 && <p className="text-sm text-slate-500">No gate results returned.</p>}
      </ul>

      <h3 className="mt-6 text-sm font-semibold text-slate-900">Reconciliation checks</h3>
      <ul className="mt-3 space-y-2">
        {analysis.reconciliation.map((check, i) => (
          <li key={i} className="rounded-md border border-slate-200 bg-white p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-medium text-slate-900">{check.name}</p>
              <StatusBadge status={check.status} />
            </div>
            <p className="mt-1 text-sm text-slate-700">{check.detail}</p>
            {check.difference && <p className="mt-1 text-xs text-amber-800">Difference: {check.difference}</p>}
            <button
              type="button"
              onClick={() => showSource(check)}
              className="mt-2 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
            >
              View source
            </button>
          </li>
        ))}
        {analysis.reconciliation.length === 0 && (
          <p className="text-sm text-slate-500">No reconciliation checks were applicable.</p>
        )}
      </ul>

      {analysis.cross_file_conflicts.length > 0 && (
        <>
          <h3 className="mt-6 text-sm font-semibold text-slate-900">Cross-file conflicts</h3>
          <ul className="mt-3 list-inside list-disc space-y-1 rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
            {analysis.cross_file_conflicts.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>
        </>
      )}

      <EvidenceDrawer open={open} onOpenChange={setOpen} content={drawerContent} initialTab="sources" />
    </div>
  );
}
