"use client";

import { useState } from "react";
import { API_BASE_URL, getSessionId, resetSession } from "@/lib/api";

export default function SettingsPage() {
  const [sessionId] = useState<string>(() => getSessionId());

  function handleReset() {
    if (typeof window === "undefined") return;
    if (window.confirm("This clears your local session id and reloads the app. Continue?")) {
      resetSession();
      window.location.reload();
    }
  }

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Settings &amp; Help</h2>

      <section className="mt-4 rounded-lg border border-slate-200 bg-white p-4">
        <h3 className="text-sm font-semibold text-slate-900">Session</h3>
        <p className="mt-1 text-sm text-slate-600">
          Your session id is generated locally and sent as <code className="font-mono">X-Session-Id</code> on every
          API request. It is stored only in this browser&apos;s local storage.
        </p>
        <p className="mt-2 rounded-md bg-slate-50 px-3 py-2 font-mono text-xs text-slate-800">{sessionId || "…"}</p>
        <p className="mt-2 text-xs text-slate-500">API base URL: {API_BASE_URL}</p>
        <button
          type="button"
          onClick={handleReset}
          className="mt-3 rounded-md border border-rose-300 bg-white px-3 py-1.5 text-sm font-medium text-rose-700 hover:bg-rose-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          Reset session
        </button>
      </section>

      <section className="mt-4 rounded-lg border border-slate-200 bg-white p-4">
        <h3 className="text-sm font-semibold text-slate-900">What this application does</h3>
        <p className="mt-1 text-sm text-slate-600">
          This is a governed financial analysis agent. It ingests financial statement files you upload, extracts and
          normalizes evidence, and answers finance questions and computes KPIs, variance, forecasts, anomaly
          candidates and profitability metrics deterministically -- with citations back to the source file, sheet or
          page, and cell or row for every material figure. It never invents financial facts, and it abstains rather
          than guess when evidence is missing or conflicting.
        </p>
      </section>

      <section className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-4">
        <h3 className="text-sm font-semibold text-amber-900">Scope limitations of this build</h3>
        <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-amber-900">
          <li>No OCR is performed on scanned/image-based PDFs -- only extractable text/table content is used.</li>
          <li>
            File scanning validates type, signature and basic structure; it is not a substitute for a production
            anti-malware pipeline.
          </li>
          <li>
            Finance Q&amp;A, KPI, variance, forecast and anomaly outputs are produced by deterministic code paths,
            not by a language model doing arithmetic -- but the narrative wording of an answer is still software
            output and should be read alongside its cited sources, not instead of them.
          </li>
          <li>
            This build is intended for local/internal deployment; it has not been through the full production
            security, load, disaster-recovery and regional-compliance certification described in CLAUDE.md sections
            9-11 and 15-16.
          </li>
          <li>
            Governance profile selection in this UI reflects configured policy metadata; it is not itself a formal
            legal/compliance sign-off.
          </li>
        </ul>
      </section>

      <section className="mt-4 rounded-lg border border-slate-200 bg-white p-4">
        <h3 className="text-sm font-semibold text-slate-900">Governing specification</h3>
        <p className="mt-1 text-sm text-slate-600">
          The full requirements this application is built against live in <code className="font-mono">CLAUDE.md</code>{" "}
          at the root of this project, covering non-negotiable principles, validation gates, the zero-hallucination
          output contract, finance methods, governance and security requirements.
        </p>
      </section>
    </div>
  );
}
