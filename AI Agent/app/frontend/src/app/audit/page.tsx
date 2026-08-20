"use client";

import { useEffect, useMemo, useState } from "react";
import { api, ApiError, type AuditEntryResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";

export default function AuditTrailPage() {
  const [entries, setEntries] = useState<AuditEntryResponse[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const [query, setQuery] = useState("");
  const guard = useGovernanceGuard();

  useEffect(() => {
    api.audit
      .list()
      .then((e) => setEntries(e))
      .catch((err) => {
        if (!guard(err)) setError(err instanceof ApiError ? err.message : "Could not load audit trail.");
      });
  }, [guard]);

  const sorted = useMemo(() => {
    return (entries ?? [])
      .slice()
      .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());
  }, [entries]);

  const filtered = useMemo(() => {
    if (!query.trim()) return sorted;
    const q = query.toLowerCase();
    return sorted.filter(
      (e) =>
        e.action.toLowerCase().includes(q) ||
        e.actor.toLowerCase().includes(q) ||
        e.correlation_id.toLowerCase().includes(q) ||
        JSON.stringify(e.detail).toLowerCase().includes(q)
    );
  }, [sorted, query]);

  function toggle(i: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(i)) next.delete(i);
      else next.add(i);
      return next;
    });
  }

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Audit Trail</h2>
      <p className="mt-1 text-sm text-slate-600">
        Immutable log of governed actions taken in this session (most recent first). Expand a row to see its full
        detail payload and correlation id.
      </p>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      <div className="mt-4">
        <label htmlFor="audit-search" className="sr-only">
          Search audit trail
        </label>
        <input
          id="audit-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search action, actor, correlation id, detail…"
          className="w-80 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        />
      </div>

      {entries === null ? (
        <p className="mt-4 text-sm text-slate-500">Loading audit trail…</p>
      ) : (
        <ul className="mt-4 space-y-2">
          {filtered.map((e, i) => (
            <li key={i} className="rounded-md border border-slate-200 bg-white">
              <button
                type="button"
                onClick={() => toggle(i)}
                aria-expanded={expanded.has(i)}
                className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
              >
                <div>
                  <p className="text-sm font-medium text-slate-900">{e.action}</p>
                  <p className="text-xs text-slate-500">
                    {new Date(e.timestamp).toLocaleString()} · actor: {e.actor} · correlation: {e.correlation_id}
                  </p>
                </div>
                <span className="text-xs font-medium text-blue-700">{expanded.has(i) ? "Hide detail" : "Show detail"}</span>
              </button>
              {expanded.has(i) && (
                <pre className="overflow-x-auto border-t border-slate-100 bg-slate-50 px-4 py-3 text-xs text-slate-800">
                  {JSON.stringify(e.detail, null, 2)}
                </pre>
              )}
            </li>
          ))}
          {filtered.length === 0 && <p className="text-sm text-slate-500">No audit entries match.</p>}
        </ul>
      )}
    </div>
  );
}
