"use client";

import { useState } from "react";
import { api, ApiError, CANONICAL_ACCOUNT_KEYS, type ForecastResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import DataTable, { type DataTableColumn } from "@/components/DataTable";
import ForecastChart from "@/components/ForecastChart";
import StatusBadge from "@/components/StatusBadge";

const METHODS = ["seasonal_naive", "naive", "exponential_smoothing", "arima", "regression"];

export default function ForecastPage() {
  const [canonicalAccount, setCanonicalAccount] = useState<string>(CANONICAL_ACCOUNT_KEYS[0]);
  const [horizon, setHorizon] = useState(4);
  const [method, setMethod] = useState("seasonal_naive");
  const [seasonLength, setSeasonLength] = useState<string>("");
  const [entity, setEntity] = useState("");
  const [scenario, setScenario] = useState("actual");
  const [result, setResult] = useState<ForecastResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const guard = useGovernanceGuard();

  async function runForecast(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.forecast.run({
        canonical_account: canonicalAccount,
        horizon,
        method,
        season_length: seasonLength ? Number(seasonLength) : undefined,
        entity: entity.trim() || undefined,
        scenario: scenario.trim() || "actual",
      });
      setResult(res);
    } catch (err) {
      if (!guard(err)) {
        setError(
          err instanceof ApiError
            ? err.errorCode === "no_series"
              ? `No data found for account "${canonicalAccount}" with scenario "${scenario}" -- upload evidence containing this account first.`
              : err.message
            : "Forecast failed for an unknown reason."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  const columns: DataTableColumn<ForecastResponse["forecast"][number]>[] = [
    { key: "period_offset", header: "Period offset", accessor: (r) => `+${r.period_offset}`, sortValue: (r) => r.period_offset },
    { key: "point_estimate", header: "Point estimate", accessor: (r) => r.point_estimate.toLocaleString(), sortValue: (r) => r.point_estimate },
    { key: "lower_80pct", header: "Lower (80%)", accessor: (r) => r.lower_80pct.toLocaleString(), sortValue: (r) => r.lower_80pct },
    { key: "upper_80pct", header: "Upper (80%)", accessor: (r) => r.upper_80pct.toLocaleString(), sortValue: (r) => r.upper_80pct },
  ];

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Forecasting</h2>
      <p className="mt-1 text-sm text-slate-600">
        Deterministic statistical forecasting with backtesting and prediction intervals. This is presented as a
        forecast, not a fact -- assumptions and limitations are shown alongside the result.
      </p>

      <form onSubmit={runForecast} className="mt-4 flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <div>
          <label htmlFor="f-account" className="block text-xs font-medium text-slate-600">
            Canonical account *
          </label>
          <select
            id="f-account"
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
          <label htmlFor="f-horizon" className="block text-xs font-medium text-slate-600">
            Horizon (periods) *
          </label>
          <input
            id="f-horizon"
            type="number"
            min={1}
            max={24}
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="mt-1 w-28 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <div>
          <label htmlFor="f-method" className="block text-xs font-medium text-slate-600">
            Method
          </label>
          <select
            id="f-method"
            value={method}
            onChange={(e) => setMethod(e.target.value)}
            className="mt-1 w-52 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          >
            {METHODS.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="f-season" className="block text-xs font-medium text-slate-600">
            Season length (optional)
          </label>
          <input
            id="f-season"
            type="number"
            min={1}
            value={seasonLength}
            onChange={(e) => setSeasonLength(e.target.value)}
            placeholder="e.g. 4"
            className="mt-1 w-32 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <div>
          <label htmlFor="f-entity" className="block text-xs font-medium text-slate-600">
            Entity (optional)
          </label>
          <input
            id="f-entity"
            value={entity}
            onChange={(e) => setEntity(e.target.value)}
            placeholder="All entities"
            className="mt-1 w-48 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <div>
          <label htmlFor="f-scenario" className="block text-xs font-medium text-slate-600">
            Scenario
          </label>
          <input
            id="f-scenario"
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
          {loading ? "Forecasting…" : "Run forecast"}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-6 space-y-6">
          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge status={result.status} />
            <span className="text-sm text-slate-600">
              Method: {result.method} (baseline: {result.baseline_method}) · trained on{" "}
              {result.training_periods.length} period(s) · horizon {result.horizon}
            </span>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <ForecastChart rows={result.forecast} trainingPeriods={result.training_periods} />
          </div>

          <div>
            <h3 className="text-sm font-semibold text-slate-900">Forecast data table</h3>
            <div className="mt-2">
              <DataTable
                columns={columns}
                rows={result.forecast}
                getRowId={(r) => String(r.period_offset)}
                exportFilename="forecast.csv"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <h3 className="text-sm font-semibold text-slate-900">Backtest metrics</h3>
              <p className="mt-2 text-sm text-slate-700">
                MAE: {result.backtest_mae ?? "Not available"} · MAPE:{" "}
                {result.backtest_mape ?? "Not available (may be undefined for zero-value periods)"} · Folds:{" "}
                {result.backtest_folds}
              </p>
            </div>
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-4">
              <h3 className="text-sm font-semibold text-amber-900">Limitations</h3>
              {result.limitations.length > 0 ? (
                <ul className="mt-2 list-inside list-disc text-sm text-amber-900">
                  {result.limitations.map((l, i) => (
                    <li key={i}>{l}</li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-amber-900">None reported.</p>
              )}
            </div>
          </div>
          <p className="text-xs text-slate-500">
            This is a forecast, not a fact. It reflects the training periods and method shown above and must not be
            presented to stakeholders as an actual outcome.
          </p>
        </div>
      )}
    </div>
  );
}
