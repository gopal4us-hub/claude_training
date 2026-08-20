"use client";

import { useState } from "react";
import { api, ApiError, type AnalysisResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import { setLatestAnalysis } from "@/lib/analysisStore";
import KpiCard from "@/components/KpiCard";
import StatusBadge from "@/components/StatusBadge";

const PROFITABILITY_KEYS = ["gross_margin", "ebitda_margin", "operating_margin", "net_margin"];

export default function ProfitabilityPage() {
  const [period, setPeriod] = useState("");
  const [entity, setEntity] = useState("");
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const guard = useGovernanceGuard();

  async function run(e: React.FormEvent) {
    e.preventDefault();
    if (!period.trim()) {
      setError("Period is required.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.analysis.run({ period: period.trim(), entity: entity.trim() || undefined });
      setResult(res);
      setLatestAnalysis(res);
    } catch (err) {
      if (!guard(err)) {
        setError(
          err instanceof ApiError
            ? err.errorCode === "no_evidence"
              ? "No validated facts are available yet -- upload and validate files first."
              : err.message
            : "Analysis failed."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  const profitabilityKpis = result?.kpis.filter((k) => PROFITABILITY_KEYS.includes(k.key)) ?? [];

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Profitability</h2>
      <p className="mt-1 text-sm text-slate-600">
        Gross, EBITDA, operating and net profitability, computed only where the required inputs and sign
        conventions are verified.
      </p>
      <div className="mt-3 rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
        Segment, customer and product profitability require documented allocation rules for shared costs. This
        application does not implement segment/product profitability allocation, and no shared cost is allocated
        without an approved driver -- this view is limited to entity-level gross/EBITDA/operating/net margin.
      </div>

      <form onSubmit={run} className="mt-4 flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <div>
          <label htmlFor="p-period" className="block text-xs font-medium text-slate-600">
            Period *
          </label>
          <input
            id="p-period"
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            placeholder="e.g. FY2025-Q4"
            className="mt-1 w-48 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <div>
          <label htmlFor="p-entity" className="block text-xs font-medium text-slate-600">
            Entity (optional)
          </label>
          <input
            id="p-entity"
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            placeholder="All entities"
            className="mt-1 w-56 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          {loading ? "Running…" : "Run profitability analysis"}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-6">
          <div className="flex items-center gap-3">
            <StatusBadge status={result.validation_status} />
            <span className="text-sm text-slate-600">
              Period {result.period}
              {result.entity ? ` · ${result.entity}` : ""}
            </span>
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {profitabilityKpis.map((kpi) => (
              <KpiCard key={kpi.key} kpi={kpi} analysisValidationStatus={result.validation_status} />
            ))}
          </div>
          {profitabilityKpis.length === 0 && (
            <p className="mt-2 text-sm text-slate-500">No profitability KPIs were returned for this period.</p>
          )}
        </div>
      )}
    </div>
  );
}
