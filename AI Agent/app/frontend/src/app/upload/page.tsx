"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, ApiError, type FileStatusResponse } from "@/lib/api";
import FileUploader from "@/components/FileUploader";
import StatusBadge from "@/components/StatusBadge";
import DataTable, { type DataTableColumn } from "@/components/DataTable";
import SyntheticBanner from "@/components/SyntheticBanner";
import { anyEntitySynthetic } from "@/lib/synthetic";

export default function UploadPage() {
  const [files, setFiles] = useState<FileStatusResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [needsGovernance, setNeedsGovernance] = useState(false);

  const load = useCallback(() => {
    api.files
      .list()
      .then((f) => {
        setFiles(f);
        setError(null);
        setNeedsGovernance(false);
      })
      .catch((err) => {
        if (err instanceof ApiError && err.errorCode === "governance_profile_not_selected") {
          setNeedsGovernance(true);
        } else {
          setError(err instanceof ApiError ? err.message : "Could not load files for this session.");
        }
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const synthetic = anyEntitySynthetic(files.flatMap((f) => f.entities));

  const columns: DataTableColumn<FileStatusResponse>[] = [
    { key: "filename", header: "File", accessor: (f) => f.original_filename, sortValue: (f) => f.original_filename },
    { key: "status", header: "Status", accessor: (f) => <StatusBadge status={f.status} />, sortValue: (f) => f.status },
    { key: "entities", header: "Entity", accessor: (f) => f.entities.join(", ") || "—", csvValue: (f) => f.entities.join("; ") },
    { key: "statement_types", header: "Statement types", accessor: (f) => f.statement_types.join(", ") || "—", csvValue: (f) => f.statement_types.join("; ") },
    { key: "periods", header: "Periods", accessor: (f) => f.periods.join(", ") || "—", csvValue: (f) => f.periods.join("; ") },
    { key: "currencies", header: "Currency", accessor: (f) => f.currencies.join(", ") || "—", csvValue: (f) => f.currencies.join("; ") },
    { key: "extraction_quality", header: "Extraction quality", accessor: (f) => f.extraction_quality ?? "—" },
    {
      key: "warnings",
      header: "Warnings",
      accessor: (f) => (f.status_reasons.length ? f.status_reasons.join("; ") : "None"),
      csvValue: (f) => f.status_reasons.join("; "),
    },
    { key: "hash", header: "Source hash (file id)", accessor: (f) => <span className="font-mono text-xs">{f.id}</span> },
  ];

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Upload &amp; Evidence</h2>
      <p className="mt-1 text-sm text-slate-600">
        Upload one or more financial statement files (XLSX, XLS, CSV, PDF, DOCX, TXT). Each file is validated,
        scanned and extracted server-side; nothing is merged across entities, periods or currencies automatically.
      </p>

      <SyntheticBanner visible={synthetic} />

      {needsGovernance && (
        <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          A governance / region profile must be selected before files can be uploaded or processed (CLAUDE.md
          section 9).{" "}
          <Link href="/governance" className="font-semibold underline hover:text-amber-950">
            Go to Governance &amp; Region
          </Link>{" "}
          to select one, then return here.
        </div>
      )}

      {!needsGovernance && (
        <div className="mt-4">
          <FileUploader
            onUploaded={(uploaded) => {
              setFiles((prev) => {
                const byId = new Map(prev.map((f) => [f.id, f]));
                uploaded.forEach((f) => byId.set(f.id, f));
                return Array.from(byId.values());
              });
            }}
          />
        </div>
      )}

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      <h3 className="mt-8 text-sm font-semibold text-slate-900">Per-file status</h3>
      {loading ? (
        <p className="mt-2 text-sm text-slate-500">Loading file status…</p>
      ) : files.length === 0 ? (
        <p className="mt-2 text-sm text-slate-500">No files uploaded yet for this session.</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {files.map((f) => (
            <li key={f.id} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-slate-200 bg-white px-3 py-2">
              <div>
                <p className="text-sm font-medium text-slate-900">{f.original_filename}</p>
                {f.is_duplicate_of && (
                  <p className="text-xs text-amber-800">Duplicate of file id {f.is_duplicate_of} (retained as separate evidence).</p>
                )}
                {f.status_reasons.length > 0 && (
                  <p className="text-xs text-slate-600">{f.status_reasons.join("; ")}</p>
                )}
              </div>
              <StatusBadge status={f.status} />
            </li>
          ))}
        </ul>
      )}

      <h3 className="mt-8 text-sm font-semibold text-slate-900">Evidence inventory</h3>
      <p className="mt-1 text-xs text-slate-500">
        File, type, entity, periods, currency, statement types, extraction quality, warnings and source hash for
        every file in this session (CLAUDE.md section 4).
      </p>
      <div className="mt-3">
        <DataTable
          columns={columns}
          rows={files}
          getRowId={(f) => f.id}
          exportFilename="evidence_inventory.csv"
          emptyMessage="No files uploaded yet."
        />
      </div>
    </div>
  );
}
