"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError, type GovernanceProfileResponse } from "@/lib/api";
import { ExclamationTriangleIcon, CheckCircleIcon } from "@/components/icons";

export default function GovernanceStatusPill() {
  const [profile, setProfile] = useState<GovernanceProfileResponse | null | undefined>(undefined);

  useEffect(() => {
    let cancelled = false;
    api.governance
      .getCurrent()
      .then((p) => {
        if (!cancelled) setProfile(p);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 404) setProfile(null);
        else setProfile(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (profile === undefined) {
    return <span className="text-xs text-slate-400">Checking governance profile…</span>;
  }

  if (!profile) {
    return (
      <Link
        href="/governance"
        className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 hover:bg-amber-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
      >
        <ExclamationTriangleIcon />
        No governance profile selected
      </Link>
    );
  }

  return (
    <Link
      href="/governance"
      className="inline-flex items-center gap-1.5 rounded-full border border-teal-200 bg-teal-50 px-2.5 py-1 text-xs font-medium text-teal-800 hover:bg-teal-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
      title={`Selected at ${profile.selected_at ?? "unknown time"}`}
    >
      <CheckCircleIcon />
      Region profile: {profile.label}
    </Link>
  );
}
