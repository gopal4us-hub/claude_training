"use client";

import { useMemo, useState, type ReactNode } from "react";

export interface DataTableColumn<T> {
  key: string;
  header: string;
  accessor: (row: T) => ReactNode;
  sortValue?: (row: T) => string | number;
  csvValue?: (row: T) => string;
}

function cellText<T>(row: T, col: DataTableColumn<T>): string {
  return col.csvValue ? col.csvValue(row) : String(col.accessor(row) ?? "");
}

/**
 * Reusable table with search, sort, CSV export and a frozen (sticky) header,
 * used across Financial Statements, Variance, Anomaly Review, Audit Trail
 * and other list views (CLAUDE.md section 12).
 */
export default function DataTable<T>({
  columns,
  rows,
  getRowId,
  caption,
  emptyMessage = "No data available.",
  exportFilename = "export.csv",
}: {
  columns: DataTableColumn<T>[];
  rows: T[];
  getRowId: (row: T, index: number) => string;
  caption?: string;
  emptyMessage?: string;
  exportFilename?: string;
}) {
  const [query, setQuery] = useState("");
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const filtered = useMemo(() => {
    if (!query.trim()) return rows;
    const q = query.toLowerCase();
    return rows.filter((r) => columns.some((c) => cellText(r, c).toLowerCase().includes(q)));
  }, [rows, query, columns]);

  const sorted = useMemo(() => {
    if (!sortKey) return filtered;
    const col = columns.find((c) => c.key === sortKey);
    if (!col) return filtered;
    const arr = [...filtered];
    arr.sort((a, b) => {
      const av = col.sortValue ? col.sortValue(a) : cellText(a, col);
      const bv = col.sortValue ? col.sortValue(b) : cellText(b, col);
      if (av < bv) return sortDir === "asc" ? -1 : 1;
      if (av > bv) return sortDir === "asc" ? 1 : -1;
      return 0;
    });
    return arr;
  }, [filtered, sortKey, sortDir, columns]);

  function toggleSort(key: string) {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  }

  function exportCsv() {
    const header = columns.map((c) => c.header).join(",");
    const lines = sorted.map((r) =>
      columns
        .map((c) => `"${cellText(r, c).replace(/"/g, '""')}"`)
        .join(",")
    );
    const csv = [header, ...lines].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = exportFilename;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <label htmlFor={`table-search-${exportFilename}`} className="sr-only">
            Search table
          </label>
          <input
            id={`table-search-${exportFilename}`}
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search…"
            className="w-64 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <button
          type="button"
          onClick={exportCsv}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          Export CSV
        </button>
      </div>
      <div className="max-h-[70vh] overflow-auto rounded-md border border-slate-200">
        <table className="w-full min-w-full text-left text-sm">
          <thead className="sticky top-0 z-10 bg-slate-50">
            <tr>
              {columns.map((c) => (
                <th key={c.key} scope="col" className="border-b border-slate-200 px-3 py-2 font-semibold text-slate-700">
                  <button
                    type="button"
                    onClick={() => toggleSort(c.key)}
                    className="flex items-center gap-1 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
                  >
                    {c.header}
                    {sortKey === c.key && <span aria-hidden="true">{sortDir === "asc" ? "▲" : "▼"}</span>}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sorted.length === 0 && (
              <tr>
                <td colSpan={columns.length} className="px-3 py-6 text-center text-slate-500">
                  {emptyMessage}
                </td>
              </tr>
            )}
            {sorted.map((row, i) => (
              <tr key={getRowId(row, i)} className="border-b border-slate-100 hover:bg-slate-50">
                {columns.map((c) => (
                  <td key={c.key} className="px-3 py-2 align-top text-slate-800">
                    {c.accessor(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-slate-500">
        {sorted.length} of {rows.length} row{rows.length === 1 ? "" : "s"} shown.{caption ? ` ${caption}` : ""}
      </p>
    </div>
  );
}
