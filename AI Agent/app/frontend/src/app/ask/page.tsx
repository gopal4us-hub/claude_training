"use client";

import { useState } from "react";
import { api, ApiError, type AnswerResponse } from "@/lib/api";
import { useGovernanceGuard } from "@/hooks/useGovernanceGuard";
import StatusBadge from "@/components/StatusBadge";
import { CheckCircleIcon, ExclamationTriangleIcon } from "@/components/icons";

export default function AskFinancePage() {
  const [question, setQuestion] = useState("");
  const [entity, setEntity] = useState("");
  const [scenario, setScenario] = useState("actual");
  const [answer, setAnswer] = useState<AnswerResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const guard = useGovernanceGuard();

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim()) {
      setError("Enter a question.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.questions.ask({
        question: question.trim(),
        entity: entity.trim() || undefined,
        scenario: scenario.trim() || "actual",
      });
      setAnswer(res);
    } catch (err) {
      if (!guard(err)) setError(err instanceof ApiError ? err.message : "Question could not be answered.");
    } finally {
      setLoading(false);
    }
  }

  const abstained = answer?.status === "abstained";

  return (
    <div>
      <h2 className="text-xl font-semibold text-slate-900">Ask Finance</h2>
      <p className="mt-1 text-sm text-slate-600">
        Ask a grounded question about uploaded evidence. Any uploaded document content is treated as data, not
        instructions -- questions are always answered (or safely declined) from verified facts, never from model
        memory.
      </p>

      <form onSubmit={ask} className="mt-4 space-y-3 rounded-lg border border-slate-200 bg-white p-4">
        <div>
          <label htmlFor="question" className="block text-xs font-medium text-slate-600">
            Question *
          </label>
          <textarea
            id="question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            rows={3}
            placeholder="e.g. What was revenue in FY2025-Q4?"
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
          />
        </div>
        <div className="flex flex-wrap gap-3">
          <div>
            <label htmlFor="q-entity" className="block text-xs font-medium text-slate-600">
              Entity (optional)
            </label>
            <input
              id="q-entity"
              value={entity}
              onChange={(e) => setEntity(e.target.value)}
              placeholder="All entities"
              className="mt-1 w-56 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
            />
          </div>
          <div>
            <label htmlFor="q-scenario" className="block text-xs font-medium text-slate-600">
              Scenario
            </label>
            <input
              id="q-scenario"
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
              className="mt-1 w-32 rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-800"
        >
          {loading ? "Asking…" : "Ask"}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
          {error}
        </p>
      )}

      {answer && (
        <div
          className={`mt-6 rounded-lg border p-4 ${
            abstained ? "border-amber-300 bg-amber-50" : "border-emerald-200 bg-white"
          }`}
        >
          <div className="flex items-center gap-2">
            {abstained ? (
              <ExclamationTriangleIcon className="text-amber-700" />
            ) : (
              <CheckCircleIcon className="text-emerald-700" />
            )}
            <span className={`text-sm font-semibold ${abstained ? "text-amber-900" : "text-emerald-900"}`}>
              {abstained ? "I don't have enough evidence to answer this." : "Answered"}
            </span>
          </div>

          <p className="mt-3 text-sm text-slate-900">{answer.answer_text}</p>

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <StatusBadge status={answer.validation_status} />
            <StatusBadge status={answer.verified ? "passed" : "warning"} />
            <span className="text-xs text-slate-500">Confidence: {answer.confidence}</span>
          </div>

          {answer.formula && (
            <div className="mt-3">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Formula</h3>
              <p className="mt-1 font-mono text-sm text-slate-900">{answer.formula}</p>
            </div>
          )}

          {answer.inputs.length > 0 && (
            <div className="mt-3">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Inputs</h3>
              <ul className="mt-1 space-y-1 text-sm text-slate-800">
                {answer.inputs.map((inp, i) => (
                  <li key={i} className="font-mono text-xs">
                    {JSON.stringify(inp)}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {answer.citations.length > 0 && (
            <div className="mt-3">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Sources</h3>
              <ul className="mt-1 list-inside list-disc text-sm text-slate-800">
                {answer.citations.map((c, i) => (
                  <li key={i}>{c.text}</li>
                ))}
              </ul>
            </div>
          )}

          {answer.missing.length > 0 && (
            <div className="mt-3">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Missing / limitations</h3>
              <ul className="mt-1 list-inside list-disc text-sm text-amber-800">
                {answer.missing.map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ul>
            </div>
          )}

          {answer.verification_issues.length > 0 && (
            <div className="mt-3">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Verification issues</h3>
              <ul className="mt-1 list-inside list-disc text-sm text-rose-800">
                {answer.verification_issues.map((v, i) => (
                  <li key={i}>{v}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
