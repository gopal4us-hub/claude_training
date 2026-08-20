"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { useState } from "react";
import { XCircleIcon } from "@/components/icons";

export interface EvidenceInput {
  name: string;
  account?: string;
  value: string;
  source: string;
}

export interface EvidenceContent {
  title: string;
  period?: string | null;
  scenario?: string | null;
  currency?: string | null;
  unit?: string | null;
  value?: string | null;
  formula?: string | null;
  rounding?: string | null;
  inputs?: EvidenceInput[];
  sources?: string[];
  missing?: string[];
  why?: string;
  validationStatus?: string | null;
}

type Tab = "formula" | "sources" | "why";

const TABS: { key: Tab; label: string }[] = [
  { key: "formula", label: "View formula" },
  { key: "sources", label: "View source" },
  { key: "why", label: "Why this result?" },
];

export default function EvidenceDrawer({
  open,
  onOpenChange,
  content,
  initialTab = "formula",
}: {
  open: boolean;
  onOpenChange: (value: boolean) => void;
  content: EvidenceContent | null;
  initialTab?: Tab;
}) {
  const [tab, setTab] = useState<Tab>(initialTab);
  const [prevOpen, setPrevOpen] = useState(open);

  if (open !== prevOpen) {
    setPrevOpen(open);
    if (open) setTab(initialTab);
  }

  if (!content) return null;

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-900/30" />
        <Dialog.Content
          className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-xl focus:outline-none"
          aria-describedby={undefined}
        >
          <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
            <div>
              <Dialog.Title className="text-base font-semibold text-slate-900">{content.title}</Dialog.Title>
              <p className="mt-1 text-xs text-slate-500">
                {[content.period, content.scenario, content.currency, content.unit].filter(Boolean).join(" · ") ||
                  "No period/currency/unit metadata provided"}
              </p>
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label="Close evidence panel"
                className="rounded-md p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
              >
                <XCircleIcon className="h-5 w-5" />
              </button>
            </Dialog.Close>
          </div>

          <div role="tablist" aria-label="Evidence detail" className="flex gap-1 border-b border-slate-200 px-3 pt-2">
            {TABS.map((t) => (
              <button
                key={t.key}
                role="tab"
                aria-selected={tab === t.key}
                onClick={() => setTab(t.key)}
                className={`rounded-t-md px-3 py-2 text-sm font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
                  tab === t.key
                    ? "border-b-2 border-blue-600 text-blue-700"
                    : "border-b-2 border-transparent text-slate-500 hover:text-slate-700"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto px-5 py-4 text-sm text-slate-700">
            {tab === "formula" && (
              <div className="space-y-3">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Formula</h3>
                  <p className="mt-1 font-mono text-sm text-slate-900">{content.formula ?? "Not a calculated value"}</p>
                </div>
                {content.value !== undefined && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Result</h3>
                    <p className="mt-1 text-sm text-slate-900">{content.value ?? "Not computed"}</p>
                  </div>
                )}
                {content.rounding && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Rounding rule</h3>
                    <p className="mt-1 text-sm text-slate-900">{content.rounding}</p>
                  </div>
                )}
                {content.missing && content.missing.length > 0 && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Missing / limitations</h3>
                    <ul className="mt-1 list-inside list-disc text-sm text-amber-800">
                      {content.missing.map((m, i) => (
                        <li key={i}>{m}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {tab === "sources" && (
              <div className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Inputs and sources</h3>
                {content.inputs && content.inputs.length > 0 ? (
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-xs text-slate-500">
                        <th className="py-1 pr-2 font-medium">Name</th>
                        <th className="py-1 pr-2 font-medium">Value</th>
                        <th className="py-1 font-medium">Source</th>
                      </tr>
                    </thead>
                    <tbody>
                      {content.inputs.map((inp, i) => (
                        <tr key={i} className="border-b border-slate-100 align-top">
                          <td className="py-1.5 pr-2 text-slate-900">{inp.name}</td>
                          <td className="py-1.5 pr-2 font-mono text-slate-900">{inp.value}</td>
                          <td className="py-1.5 text-slate-500">{inp.source}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : content.sources && content.sources.length > 0 ? (
                  <ul className="list-inside list-disc space-y-1">
                    {content.sources.map((s, i) => (
                      <li key={i} className="font-mono text-xs text-slate-700">
                        {s}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-slate-500">No source locators were returned for this item.</p>
                )}
              </div>
            )}

            {tab === "why" && (
              <div className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Why this result?</h3>
                <p className="text-sm text-slate-800">
                  {content.why ??
                    "This value is produced deterministically from the formula and inputs shown in the Formula tab, " +
                      "each traced to the source cited in the View source tab. No language model estimated this number."}
                </p>
                {content.validationStatus && (
                  <p className="text-sm text-slate-600">
                    Validation status for this analysis: <span className="font-medium">{content.validationStatus}</span>.
                  </p>
                )}
              </div>
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
