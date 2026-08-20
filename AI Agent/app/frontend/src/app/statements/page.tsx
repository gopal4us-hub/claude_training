"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api, ApiError, type FactResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import DataTable, { type DataTableColumn } from "@/components/DataTable";
import SyntheticBanner from "@/components/SyntheticBanner";
import { anyEntitySynthetic } from "@/lib/synthetic";

const ALL = "__all__";

export default function StatementsPage() {
  const [facts, setFacts] = useState<FactResponse[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [needsGovernance, setNeedsGovernance] = useState(false);
  const [statementType, setStatementType] = useState(ALL);
  const [entity, setEntity] = useState(ALL);
  const [period, setPeriod] = useState(ALL);
  const guard = useGovernanceGuard();

  useEffect(() => {
    api.facts
      .list()
      .then((f) => {
        setFacts(f);
        setNeedsGovernance(false);
      })
      .catch((err) => {
        if (err instanceof ApiError && err.errorCode === "governance_profile_not_selected") {
          setNeedsGovernance(true);
        } else if (!guard(err)) {
          setError(err instanceof ApiError ? err.message : "Could not load facts.");
        }
      });
  }, [guard]);

  const statementTypes = useMemo(() => Array.from(new Set((facts ?? []).map((f) => f.statement_type))).sort(), [facts]);
  const entities = useMemo(() => Array.from(new Set((facts ?? []).map((f) => f.entity))).sort(), [facts]);
  const periods = useMemo(() => Array.from(new Set((facts ?? []).map((f) => f.period))).sort(), [facts]);

  const filtered = useMemo(() => {
    return (facts ?? []).filter(
      (f) =>
        (statementType === ALL || f.statement_type === statementType) &&
        (entity === ALL || f.entity === entity) &&
        (period === ALL || f.period === period)
    );
  }, [facts, statementType, entity, period]);

  const synthetic = anyEntitySynthetic((facts ?? []).map((f) => f.entity));

  const columns: DataTableColumn<FactResponse>[] = [
    { key: "entity", header: "Entity", accessor: (f) => f.entity },
    { key: "statement_type", header: "Statement", accessor: (f) => f.statement_type },
    { key: "account", header: "Account (as reported)", accessor: (f) => f.account },
    { key: "canonical_account", header: "Canonical account", accessor: (f) => f.canonical_account ?? "Unmapped" },
    { key: "period", header: "Period", accessor: (f) => f.period },
    { key: "scenario", header: "Scenario", accessor: (f) => f.scenario },
    { key: "currency", header: "Currency", accessor: (f) => f.currency },
    { key: "unit", header: "Unit", accessor: (f) => f.unit },
    { key: "amount", header: "Amount", accessor: (f) => <span className="font-mono">{f.amount}</span>, sortValue: (f) => Number(f.amount) },
    { key: "source_filename", header: "Source file", accessor: (f) => f.source_filename },
    { key: "sheet_or_page", header: "Sheet/Page", accessor: (f) => f.sheet_or_page },
    { key: "cell_or_row", header: "Cell/Row", accessor: (f) => f.cell_or_row },
  ];

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Financial Statements</h2>
      <p className="mt-1 text-sm text-slate-600">
        Every normalized fact extracted from uploaded evidence, with its exact source locator (file, sheet/page,
        cell/row). This is the raw evidence inventory behind every KPI and answer in this application.
      </p>

      <SyntheticBanner visible={synthetic} />

      {needsGovernance && (
        <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          A governance / region profile must be selected before evidence can be viewed.{" "}
          <Link href="/governance" className="font-semibold underline hover:text-amber-950">
            Go to Governance &amp; Region
          </Link>
          .
        </div>
      )}
      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      {!needsGovernance && (
        <>
          <div className="mt-4 flex flex-wrap gap-3">
            <Filter label="Statement type" value={statementType} onChange={setStatementType} options={statementTypes} />
            <Filter label="Entity" value={entity} onChange={setEntity} options={entities} />
            <Filter label="Period" value={period} onChange={setPeriod} options={periods} />
          </div>

          <div className="mt-4">
            {facts === null ? (
              <p className="text-sm text-slate-500">Loading facts…</p>
            ) : (
              <DataTable
                columns={columns}
                rows={filtered}
                getRowId={(f, i) => `${f.source_filename}-${f.sheet_or_page}-${f.cell_or_row}-${i}`}
                exportFilename="financial_facts.csv"
                emptyMessage="No facts match the current filters, or no files have been uploaded yet."
              />
            )}
          </div>
        </>
      )}
    </div>
  );
}

function Filter({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
}) {
  const id = `filter-${label.toLowerCase().replace(/\s+/g, "-")}`;
  return (
    <div>
      <label htmlFor={id} className="block text-xs font-medium text-slate-600">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
      >
        <option value={ALL}>All</option>
        {options.map((o) => (
          <option key={o} value={o}>
            {o}
          </option>
        ))}
      </select>
    </div>
  );
}
