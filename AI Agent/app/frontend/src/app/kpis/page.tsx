"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api, ApiError, type AnalysisResponse, type FactResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import { setLatestAnalysis } from "@/lib/analysisStore";
import StatusBadge from "@/components/StatusBadge";
import KpiCard from "@/components/KpiCard";
import SyntheticBanner from "@/components/SyntheticBanner";
import { anyEntitySynthetic } from "@/lib/synthetic";

export default function KpiAnalysisPage() {
  const [facts, setFacts] = useState<FactResponse[]>([]);
  const [period, setPeriod] = useState("");
  const [priorPeriod, setPriorPeriod] = useState("");
  const [entity, setEntity] = useState("");
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const guard = useGovernanceGuard();

  useEffect(() => {
    api.facts.list().then(setFacts).catch(() => undefined);
  }, []);

  const periods = useMemo(() => Array.from(new Set(facts.map((f) => f.period))).sort(), [facts]);
  const entities = useMemo(() => Array.from(new Set(facts.map((f) => f.entity))).sort(), [facts]);
  const synthetic = anyEntitySynthetic(entities);

  async function runAnalysis(e: React.FormEvent) {
    e.preventDefault();
    if (!period.trim()) {
      setError("Period is required.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.analysis.run({
        period: period.trim(),
        prior_period: priorPeriod.trim() || undefined,
        entity: entity.trim() || undefined,
      });
      setResult(res);
      setLatestAnalysis(res);
    } catch (err) {
      if (!guard(err)) {
        setError(
          err instanceof ApiError
            ? err.errorCode === "no_evidence"
              ? "No validated facts are available yet -- upload and validate files on the Upload & Evidence page first."
              : err.message
            : "Analysis failed for an unknown reason."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">KPI Analysis</h2>
      <p className="mt-1 text-sm text-slate-600">
        Choose a period to run the deterministic KPI and reconciliation engine. Every KPI card below shows its
        formula, inputs, sources and validation status -- values are never estimated by a model.
      </p>

      <SyntheticBanner visible={synthetic} />

      <form onSubmit={runAnalysis} className="mt-4 flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <div>
          <label htmlFor="period" className="block text-xs font-medium text-slate-600">
            Period *
          </label>
          <input
            id="period"
            list="period-options"
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            placeholder="e.g. FY2025-Q4"
            className="mt-1 w-48 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
          <datalist id="period-options">
            {periods.map((p) => (
              <option key={p} value={p} />
            ))}
          </datalist>
        </div>
        <div>
          <label htmlFor="prior-period" className="block text-xs font-medium text-slate-600">
            Prior period (optional)
          </label>
          <input
            id="prior-period"
            list="period-options"
            value={priorPeriod}
            onChange={(e) => setPriorPeriod(e.target.value)}
            placeholder="e.g. FY2024-Q4"
            className="mt-1 w-48 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <div>
          <label htmlFor="entity" className="block text-xs font-medium text-slate-600">
            Entity (optional)
          </label>
          <input
            id="entity"
            list="entity-options"
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            placeholder="All entities"
            className="mt-1 w-56 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
          <datalist id="entity-options">
            {entities.map((e) => (
              <option key={e} value={e} />
            ))}
          </datalist>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          {loading ? "Running…" : "Run analysis"}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-6">
          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge status={result.validation_status} />
            <span className="text-sm text-slate-600">
              Analysis {result.id} · period {result.period}
              {result.prior_period ? ` vs ${result.prior_period}` : ""}
              {result.entity ? ` · ${result.entity}` : ""}
            </span>
            <Link href="/data-quality" className="text-sm font-medium text-blue-700 underline hover:text-blue-800">
              View gates &amp; reconciliation
            </Link>
          </div>

          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {result.kpis.map((kpi) => (
              <KpiCard key={kpi.key} kpi={kpi} analysisValidationStatus={result.validation_status} />
            ))}
          </div>
          {result.kpis.length === 0 && <p className="mt-2 text-sm text-slate-500">No KPIs were returned.</p>}
        </div>
      )}
    </div>
  );
}
