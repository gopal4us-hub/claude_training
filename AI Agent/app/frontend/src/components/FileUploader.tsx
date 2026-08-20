"use client";

import { useRef, useState } from "react";
import { api, ApiError, type FileStatusResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";

const ACCEPTED = ".xlsx,.xls,.csv,.pdf,.docx,.txt";

/**
 * Drag-and-drop + file-picker multi-upload control (CLAUDE.md section 4).
 * The backend validates type/signature/malware/limits server-side; this
 * component only offers a picker and shows the resulting per-file status
 * objects it gets back -- it never fabricates a "success" state itself.
 */
export default function FileUploader({
  onUploaded,
  disabled,
}: {
  onUploaded: (files: FileStatusResponse[]) => void;
  disabled?: boolean;
}) {
  const [pending, setPending] = useState<File[]>([]);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const guard = useGovernanceGuard();

  function addFiles(list: FileList | File[]) {
    setPending((prev) => [...prev, ...Array.from(list)]);
  }

  function removePending(index: number) {
    setPending((prev) => prev.filter((_, i) => i !== index));
  }

  async function doUpload() {
    if (pending.length === 0) return;
    setUploading(true);
    setError(null);
    try {
      const result = await api.files.upload(pending);
      onUploaded(result);
      setPending([]);
    } catch (err) {
      if (!guard(err)) {
        setError(err instanceof ApiError ? err.message : "Upload failed for an unknown reason.");
      }
    } finally {
      setUploading(false);
    }
  }

  return (
    <div>
      <div
        role="button"
        tabIndex={0}
        aria-disabled={disabled}
        aria-label="Drag and drop financial statement files here, or press Enter to browse for files"
        onClick={() => !disabled && inputRef.current?.click()}
        onKeyDown={(e) => {
          if (!disabled && (e.key === "Enter" || e.key === " ")) {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          if (!disabled && e.dataTransfer.files?.length) addFiles(e.dataTransfer.files);
        }}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-10 text-center transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
          dragOver ? "border-blue-500 bg-blue-50" : "border-slate-300 bg-slate-50"
        } ${disabled ? "cursor-not-allowed opacity-60" : ""}`}
      >
        <p className="text-sm font-medium text-slate-700">Drag and drop files here, or click to browse</p>
        <p className="mt-1 text-xs text-slate-500">
          Accepted: XLSX, XLS, CSV, PDF, DOCX, TXT. Limits are enforced by the server (default 20 files / session, 25
          MB / file, 200 MB / session).
        </p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept={ACCEPTED}
          disabled={disabled}
          className="sr-only"
          aria-hidden="true"
          tabIndex={-1}
          onChange={(e) => {
            if (e.target.files?.length) addFiles(e.target.files);
            e.target.value = "";
          }}
        />
      </div>

      {pending.length > 0 && (
        <ul className="mt-3 divide-y divide-slate-100 rounded-md border border-slate-200 bg-white">
          {pending.map((f, i) => (
            <li key={`${f.name}-${i}`} className="flex items-center justify-between gap-2 px-3 py-2 text-sm">
              <span className="truncate text-slate-800">
                {f.name} <span className="text-slate-400">({Math.ceil(f.size / 1024)} KB)</span>
              </span>
              <button
                type="button"
                onClick={() => removePending(i)}
                className="rounded-md px-2 py-1 text-xs font-medium text-slate-500 hover:bg-slate-100 hover:text-rose-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-3 flex items-center gap-3">
        <button
          type="button"
          disabled={disabled || uploading || pending.length === 0}
          onClick={doUpload}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          {uploading ? "Uploading…" : `Upload ${pending.length || ""} file${pending.length === 1 ? "" : "s"}`.trim()}
        </button>
        {pending.length > 0 && !uploading && (
          <button
            type="button"
            onClick={() => setPending([])}
            className="rounded-md px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          >
            Clear selection
          </button>
        )}
      </div>

      {error && (
        <p role="alert" className="mt-3 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}
    </div>
  );
}
