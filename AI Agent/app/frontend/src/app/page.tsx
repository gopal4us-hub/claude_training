"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError, type FileStatusResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import { getLatestAnalysis, subscribeLatestAnalysis } from "@/lib/analysisStore";
import type { AnalysisResponse } from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";
import SyntheticBanner from "@/components/SyntheticBanner";
import { anyEntitySynthetic } from "@/lib/synthetic";

const QUICK_LINKS = [
  { href: "/upload", label: "Upload & Evidence", desc: "Add financial statement files and review evidence quality." },
  { href: "/kpis", label: "KPI Analysis", desc: "Run a period analysis and view formula-traced KPIs." },
  { href: "/ask", label: "Ask Finance", desc: "Ask a grounded question with citations, or get a safe abstention." },
  { href: "/governance", label: "Governance & Region", desc: "Select or review the session's policy profile." },
];

export default function DashboardPage() {
  const [files, setFiles] = useState<FileStatusResponse[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(() => getLatestAnalysis());
  const guard = useGovernanceGuard();

  useEffect(() => subscribeLatestAnalysis(() => setAnalysis(getLatestAnalysis())), []);

  useEffect(() => {
    api.files
      .list()
      .then(setFiles)
      .catch((err) => {
        if (!guard(err)) setError(err instanceof ApiError ? err.message : "Could not load files.");
      });
  }, [guard]);

  const readyCount = files?.filter((f) => f.status === "ready" || f.status === "warning").length ?? 0;
  const rejectedCount = files?.filter((f) => f.status === "rejected").length ?? 0;
  const synthetic = anyEntitySynthetic(files?.flatMap((f) => f.entities) ?? []);

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Dashboard</h2>
      <p className="mt-1 text-sm text-slate-600">
        Session overview. Every figure below traces back to uploaded evidence or a deterministic calculation --
        nothing here is estimated by a language model.
      </p>

      <SyntheticBanner visible={synthetic} />
      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Files uploaded this session</p>
          <p className="mt-2 text-3xl font-semibold text-slate-900">{files === null ? "—" : files.length}</p>
          <p className="mt-1 text-xs text-slate-500">
            {files === null ? "Loading…" : `${readyCount} ready/warning, ${rejectedCount} rejected`}
          </p>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Last analysis validation</p>
          <div className="mt-2">
            {analysis ? (
              <StatusBadge status={analysis.validation_status} />
            ) : (
              <span className="text-sm text-slate-500">No analysis run yet</span>
            )}
          </div>
          {analysis && (
            <p className="mt-2 text-xs text-slate-500">
              Period {analysis.period}
              {analysis.entity ? ` · ${analysis.entity}` : ""} · run {new Date(analysis.created_at).toLocaleString()}
            </p>
          )}
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Scope of this build</p>
          <p className="mt-2 text-sm text-slate-700">
            No OCR, no real malware scanning, deterministic-only Q&amp;A, local-only deployment. See{" "}
            <Link href="/settings" className="font-medium text-blue-700 underline hover:text-blue-800">
              Settings &amp; Help
            </Link>{" "}
            for full limitations.
          </p>
        </div>
      </div>

      <h3 className="mt-8 text-sm font-semibold text-slate-900">Quick links</h3>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        {QUICK_LINKS.map((l) => (
          <Link
            key={l.href}
            href={l.href}
            className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm hover:border-blue-300 hover:bg-blue-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          >
            <p className="text-sm font-semibold text-slate-900">{l.label}</p>
            <p className="mt-1 text-xs text-slate-600">{l.desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
