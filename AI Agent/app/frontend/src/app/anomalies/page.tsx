"use client";

import { useState } from "react";
import { api, ApiError, CANONICAL_ACCOUNT_KEYS, type AnomalyResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import StatusBadge from "@/components/StatusBadge";
import DataTable, { type DataTableColumn } from "@/components/DataTable";

export default function AnomaliesPage() {
  const [canonicalAccount, setCanonicalAccount] = useState<string>(CANONICAL_ACCOUNT_KEYS[0]);
  const [entity, setEntity] = useState("");
  const [scenario, setScenario] = useState("actual");
  const [rows, setRows] = useState<AnomalyResponse[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const guard = useGovernanceGuard();

  async function run(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.anomalies.run({
        canonical_account: canonicalAccount,
        entity: entity.trim() || undefined,
        scenario: scenario.trim() || "actual",
      });
      setRows(res);
    } catch (err) {
      if (!guard(err)) setError(err instanceof ApiError ? err.message : "Anomaly detection failed.");
    } finally {
      setLoading(false);
    }
  }

  const columns: DataTableColumn<AnomalyResponse>[] = [
    { key: "period", header: "Period", accessor: (r) => r.period },
    { key: "account", header: "Account", accessor: (r) => r.account },
    { key: "value", header: "Value", accessor: (r) => r.value.toLocaleString(), sortValue: (r) => r.value },
    { key: "method", header: "Method", accessor: (r) => r.method },
    { key: "magnitude", header: "Magnitude", accessor: (r) => r.magnitude.toFixed(2), sortValue: (r) => r.magnitude },
    { key: "reason", header: "Reason", accessor: (r) => r.reason },
    { key: "confidence", header: "Confidence", accessor: (r) => r.confidence },
    { key: "status", header: "Status", accessor: (r) => <StatusBadge status={r.status} /> },
    { key: "source", header: "Source", accessor: (r) => <span className="font-mono text-xs">{r.source}</span> },
  ];

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Anomaly Review</h2>
      <p className="mt-1 text-sm text-slate-600">
        Statistical outlier candidates for a chosen account, combining robust z-score/MAD and IQR methods. These are{" "}
        <strong>review candidates only</strong> -- this application never labels a candidate as fraud or an error;
        every row requires human review before any conclusion is drawn.
      </p>

      <form onSubmit={run} className="mt-4 flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <div>
          <label htmlFor="a-account" className="block text-xs font-medium text-slate-600">
            Canonical account *
          </label>
          <select
            id="a-account"
            value={canonicalAccount}
            onChange={(e) => setCanonicalAccount(e.target.value)}
            className="mt-1 w-56 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          >
            {CANONICAL_ACCOUNT_KEYS.map((k) => (
              <option key={k} value={k}>
                {k}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="a-entity" className="block text-xs font-medium text-slate-600">
            Entity (optional)
          </label>
          <input
            id="a-entity"
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            placeholder="All entities"
            className="mt-1 w-48 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <div>
          <label htmlFor="a-scenario" className="block text-xs font-medium text-slate-600">
            Scenario
          </label>
          <input
            id="a-scenario"
            value={scenario}
            onChange={(e) => setScenario(e.target.value)}
            className="mt-1 w-32 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          {loading ? "Checking…" : "Check for anomalies"}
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
            getRowId={(r, i) => `${r.account}-${r.period}-${r.method}-${i}`}
            exportFilename="anomaly_candidates.csv"
            emptyMessage="No review candidates were found for this account/scenario -- this does not certify the account is error-free, only that no statistical outlier was detected by the configured methods."
          />
        </div>
      )}
    </div>
  );
}
