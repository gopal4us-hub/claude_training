"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, ApiError, type GovernanceProfileOption, type GovernanceProfileResponse } from "@/lib/api";
import { CheckCircleIcon } from "@/components/icons";

export default function GovernancePage() {
  return (
    <Suspense fallback={<p className="text-sm text-slate-500">Loading…</p>}>
      <GovernancePageInner />
    </Suspense>
  );
}

function GovernancePageInner() {
  const searchParams = useSearchParams();
  const required = searchParams.get("required") === "1";

  const [profiles, setProfiles] = useState<GovernanceProfileOption[] | null>(null);
  const [current, setCurrent] = useState<GovernanceProfileResponse | null>(null);
  const [selecting, setSelecting] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function loadCurrent() {
    api.governance
      .getCurrent()
      .then(setCurrent)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 404) setCurrent(null);
      });
  }

  useEffect(() => {
    api.governance
      .listProfiles()
      .then(setProfiles)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load governance profiles."));
    loadCurrent();
  }, []);

  async function select(profileKey: string) {
    setSelecting(profileKey);
    setError(null);
    try {
      const res = await api.governance.select(profileKey);
      setCurrent(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not select this governance profile.");
    } finally {
      setSelecting(null);
    }
  }

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Governance &amp; Region</h2>
      <p className="mt-1 text-sm text-slate-600">
        Every session must resolve a region/policy profile before any data can be uploaded or processed (CLAUDE.md
        section 9). Selecting a profile here does not by itself constitute a compliance claim -- controls still
        require legal/compliance approval and retained evidence.
      </p>

      {required && (
        <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          You were sent here because the action you tried requires a governance profile to be selected first. Pick
          one below, then go back to what you were doing.
        </div>
      )}

      <div className="mt-4 rounded-md border border-slate-200 bg-white px-4 py-3">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Current profile for this session</p>
        {current ? (
          <p className="mt-1 flex items-center gap-2 text-sm text-slate-900">
            <CheckCircleIcon className="text-emerald-700" />
            {current.label} <span className="text-slate-400">({current.profile_key})</span> -- selected{" "}
            {current.selected_at ? new Date(current.selected_at).toLocaleString() : "unknown time"}
          </p>
        ) : (
          <p className="mt-1 text-sm text-slate-600">No profile selected yet for this session.</p>
        )}
      </div>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      <h3 className="mt-6 text-sm font-semibold text-slate-900">Available profiles</h3>
      {profiles === null ? (
        <p className="mt-2 text-sm text-slate-500">Loading profiles…</p>
      ) : (
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {profiles.map((p) => {
            const active = current?.profile_key === p.profile_key;
            return (
              <div
                key={p.profile_key}
                className={`rounded-lg border p-4 ${active ? "border-blue-300 bg-blue-50" : "border-slate-200 bg-white"}`}
              >
                <div className="flex items-start justify-between gap-2">
                  <h4 className="text-sm font-semibold text-slate-900">{p.label}</h4>
                  {active && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-blue-200 bg-white px-2 py-0.5 text-xs font-medium text-blue-800">
                      <CheckCircleIcon /> Selected
                    </span>
                  )}
                </div>
                <dl className="mt-2 space-y-1 text-xs text-slate-600">
                  <div>
                    <dt className="inline font-medium">Data residency: </dt>
                    <dd className="inline">{p.data_residency}</dd>
                  </div>
                  <div>
                    <dt className="inline font-medium">Retention: </dt>
                    <dd className="inline">{p.retention_days} days</dd>
                  </div>
                  <div>
                    <dt className="inline font-medium">Human approval required for export: </dt>
                    <dd className="inline">{p.requires_human_approval_for_export ? "Yes" : "No"}</dd>
                  </div>
                </dl>
                {p.notes && <p className="mt-2 text-xs text-slate-500">{p.notes}</p>}
                <button
                  type="button"
                  onClick={() => select(p.profile_key)}
                  disabled={selecting !== null || active}
                  className="mt-3 rounded-md border border-blue-600 bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:border-slate-300 disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
                >
                  {active ? "Currently selected" : selecting === p.profile_key ? "Selecting…" : "Select this profile"}
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
