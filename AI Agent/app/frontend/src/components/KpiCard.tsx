"use client";

import { useState } from "react";
import type { KpiResponse } from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";
import EvidenceDrawer, { type EvidenceContent } from "@/components/EvidenceDrawer";

export default function KpiCard({
  kpi,
  analysisValidationStatus,
}: {
  kpi: KpiResponse;
  analysisValidationStatus?: string;
}) {
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState<"formula" | "sources" | "why">("formula");

  const content: EvidenceContent = {
    title: kpi.label,
    period: kpi.period,
    scenario: kpi.scenario,
    currency: kpi.currency,
    unit: kpi.unit,
    value: kpi.value,
    formula: kpi.formula,
    rounding: kpi.rounding,
    missing: kpi.missing,
    validationStatus: analysisValidationStatus,
    inputs: kpi.inputs.map((i) => ({ name: i.name, account: i.account, value: i.value, source: i.source })),
    why:
      kpi.status === "computed"
        ? `${kpi.label} was computed with formula "${kpi.formula}" using ${kpi.inputs.length} input${
            kpi.inputs.length === 1 ? "" : "s"
          } traced to the sources listed in the View source tab, using registry version ${kpi.registry_version}.`
        : `${kpi.label} could not be computed for ${kpi.period} because required evidence is missing: ${
            kpi.missing.join("; ") || "no further detail was provided"
          }. No value was estimated or assumed.`,
  };

  function openTab(t: "formula" | "sources" | "why") {
    setTab(t);
    setOpen(true);
  }

  const metaLine = [kpi.period, kpi.scenario, kpi.currency, kpi.unit].filter(Boolean).join(" · ");

  return (
    <div className="flex flex-col justify-between rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div>
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-sm font-semibold text-slate-900">{kpi.label}</h3>
          <StatusBadge status={kpi.status} />
        </div>
        <p className="mt-1 text-xs text-slate-500">{metaLine || "Period/currency/unit not provided"}</p>
        <p className="mt-3 text-2xl font-semibold text-slate-900">
          {kpi.value ?? <span className="text-base font-normal text-slate-400">Not computable</span>}
        </p>
        {kpi.missing.length > 0 && (
          <ul className="mt-2 list-inside list-disc text-xs text-amber-800">
            {kpi.missing.map((m, i) => (
              <li key={i}>{m}</li>
            ))}
          </ul>
        )}
      </div>
      <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-3 text-xs">
        <button
          type="button"
          onClick={() => openTab("why")}
          className="rounded-md border border-slate-200 px-2.5 py-1.5 font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          Why this result?
        </button>
        <button
          type="button"
          onClick={() => openTab("formula")}
          className="rounded-md border border-slate-200 px-2.5 py-1.5 font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          View formula
        </button>
        <button
          type="button"
          onClick={() => openTab("sources")}
          className="rounded-md border border-slate-200 px-2.5 py-1.5 font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          View source
        </button>
      </div>
      <EvidenceDrawer open={open} onOpenChange={setOpen} content={content} initialTab={tab} />
    </div>
  );
}
