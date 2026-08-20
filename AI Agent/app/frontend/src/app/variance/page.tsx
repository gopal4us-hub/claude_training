"use client";

import { useEffect, useMemo, useState } from "react";
import { api, ApiError, type FactResponse, type VarianceResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import StatusBadge from "@/components/StatusBadge";
import DataTable, { type DataTableColumn } from "@/components/DataTable";
import EvidenceDrawer, { type EvidenceContent } from "@/components/EvidenceDrawer";

export default function VariancePage() {
  const [facts, setFacts] = useState<FactResponse[]>([]);
  const [period, setPeriod] = useState("");
  const [actualScenario, setActualScenario] = useState("actual");
  const [baselineScenario, setBaselineScenario] = useState("budget");
  const [entity, setEntity] = useState("");
  const [rows, setRows] = useState<VarianceResponse[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [drawer, setDrawer] = useState<EvidenceContent | null>(null);
  const [open, setOpen] = useState(false);
  const guard = useGovernanceGuard();

  useEffect(() => {
    api.facts.list().then(setFacts).catch(() => undefined);
  }, []);

  const periods = useMemo(() => Array.from(new Set(facts.map((f) => f.period))).sort(), [facts]);
  const scenarios = useMemo(() => Array.from(new Set(facts.map((f) => f.scenario))).sort(), [facts]);
  const entities = useMemo(() => Array.from(new Set(facts.map((f) => f.entity))).sort(), [facts]);

  async function runVariance(e: React.FormEvent) {
    e.preventDefault();
    if (!period.trim()) {
      setError("Period is required.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.variance.run({
        period: period.trim(),
        actual_scenario: actualScenario.trim() || "actual",
        baseline_scenario: baselineScenario.trim() || "budget",
        entity: entity.trim() || undefined,
      });
      setRows(res);
    } catch (err) {
      if (!guard(err)) setError(err instanceof ApiError ? err.message : "Variance calculation failed.");
    } finally {
      setLoading(false);
    }
  }

  function viewSource(r: VarianceResponse) {
    setDrawer({
      title: `Variance: ${r.account}`,
      period: r.period,
      formula: "Absolute variance = Actual - Baseline; Percentage variance = (Actual - Baseline) / ABS(Baseline)",
      value: r.absolute_variance,
      missing: r.missing,
      sources: [
        r.actual_source ? `Actual (${r.actual_scenario}): ${r.actual_source}` : `Actual (${r.actual_scenario}): source unavailable`,
        r.baseline_source
          ? `Baseline (${r.baseline_scenario}): ${r.baseline_source}`
          : `Baseline (${r.baseline_scenario}): source unavailable`,
      ],
      why:
        r.direction_label === "neutral"
          ? "Favorable/unfavorable classification requires a known account behavior; this account's classification is not yet configured, so a neutral label is shown rather than guessing."
          : `Classified as ${r.direction_label} based on the account's known behavior (e.g. higher revenue is favorable, higher expense is unfavorable).`,
    });
    setOpen(true);
  }

  const columns: DataTableColumn<VarianceResponse>[] = [
    { key: "account", header: "Account", accessor: (r) => r.account },
    { key: "actual_value", header: `Actual (${actualScenario})`, accessor: (r) => r.actual_value ?? "—" },
    { key: "baseline_value", header: `Baseline (${baselineScenario})`, accessor: (r) => r.baseline_value ?? "—" },
    { key: "absolute_variance", header: "Absolute variance", accessor: (r) => r.absolute_variance ?? "—" },
    { key: "percentage_variance", header: "% variance", accessor: (r) => r.percentage_variance ?? "—" },
    { key: "direction_label", header: "Direction", accessor: (r) => <StatusBadge status={r.direction_label} /> },
    { key: "status", header: "Status", accessor: (r) => <StatusBadge status={r.status} /> },
    {
      key: "missing",
      header: "Missing",
      accessor: (r) => (r.missing.length ? r.missing.join("; ") : "None"),
    },
    {
      key: "source",
      header: "Source",
      accessor: (r) => (
        <button
          type="button"
          onClick={() => viewSource(r)}
          className="rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          View source
        </button>
      ),
    },
  ];

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Variance Analysis</h2>
      <p className="mt-1 text-sm text-slate-600">
        Compares actual against a baseline scenario (e.g. budget) for every recognized account in a period.
        Favorable/unfavorable direction is only labeled once account behavior is known; otherwise it is shown as
        neutral. No causal driver is implied by magnitude alone.
      </p>

      <form onSubmit={runVariance} className="mt-4 flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <Field label="Period *" htmlFor="v-period">
          <input
            id="v-period"
            list="v-periods"
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            placeholder="e.g. FY2025-Q4"
            className="mt-1 w-44 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
          <datalist id="v-periods">
            {periods.map((p) => (
              <option key={p} value={p} />
            ))}
          </datalist>
        </Field>
        <Field label="Actual scenario" htmlFor="v-actual">
          <input
            id="v-actual"
            list="v-scenarios"
            value={actualScenario}
            onChange={(e) => setActualScenario(e.target.value)}
            className="mt-1 w-36 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </Field>
        <Field label="Baseline scenario" htmlFor="v-baseline">
          <input
            id="v-baseline"
            list="v-scenarios"
            value={baselineScenario}
            onChange={(e) => setBaselineScenario(e.target.value)}
            className="mt-1 w-36 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
          <datalist id="v-scenarios">
            {scenarios.map((s) => (
              <option key={s} value={s} />
            ))}
          </datalist>
        </Field>
        <Field label="Entity (optional)" htmlFor="v-entity">
          <input
            id="v-entity"
            list="v-entities"
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            placeholder="All entities"
            className="mt-1 w-52 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
          <datalist id="v-entities">
            {entities.map((e) => (
              <option key={e} value={e} />
            ))}
          </datalist>
        </Field>
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          {loading ? "Calculating…" : "Run variance"}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      {rows && (
        <div className="mt-6">
          <DataTable
            columns={columns}
            rows={rows}
            getRowId={(r, i) => `${r.account}-${i}`}
            exportFilename="variance_analysis.csv"
            emptyMessage="No variance rows were returned for this period/scenario combination."
          />
        </div>
      )}

      <EvidenceDrawer open={open} onOpenChange={setOpen} content={drawer} initialTab="sources" />
    </div>
  );
}

function Field({ label, htmlFor, children }: { label: string; htmlFor: string; children: React.ReactNode }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="block text-xs font-medium text-slate-600">
        {label}
      </label>
      {children}
    </div>
  );
}
