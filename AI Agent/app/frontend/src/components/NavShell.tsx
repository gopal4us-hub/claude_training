"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import GovernanceStatusPill from "@/components/GovernanceStatusPill";

const NAV_ITEMS: { href: string; label: string }[] = [
  { href: "/", label: "Dashboard" },
  { href: "/upload", label: "Upload & Evidence" },
  { href: "/data-quality", label: "Data Quality" },
  { href: "/statements", label: "Financial Statements" },
  { href: "/kpis", label: "KPI Analysis" },
  { href: "/variance", label: "Variance Analysis" },
  { href: "/forecast", label: "Forecasting" },
  { href: "/anomalies", label: "Anomaly Review" },
  { href: "/profitability", label: "Profitability" },
  { href: "/ask", label: "Ask Finance" },
  { href: "/exports", label: "Reports & Exports" },
  { href: "/audit", label: "Audit Trail" },
  { href: "/governance", label: "Governance & Region" },
  { href: "/settings", label: "Settings & Help" },
];

export default function NavShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 md:flex-row">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2 focus:shadow"
      >
        Skip to main content
      </a>

      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 md:hidden">
        <span className="text-sm font-semibold text-slate-900">Governed Financial Analysis Agent</span>
        <button
          type="button"
          aria-expanded={mobileOpen}
          aria-controls="primary-navigation"
          onClick={() => setMobileOpen((v) => !v)}
          className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        >
          {mobileOpen ? "Close menu" : "Menu"}
        </button>
      </header>

      <nav
        id="primary-navigation"
        aria-label="Primary"
        className={`w-full shrink-0 border-b border-slate-200 bg-white md:block md:w-64 md:border-b-0 md:border-r ${
          mobileOpen ? "block" : "hidden"
        }`}
      >
        <div className="hidden px-5 py-5 md:block">
          <p className="text-sm font-semibold text-slate-900">Governed Financial</p>
          <p className="text-sm font-semibold text-slate-900">Analysis Agent</p>
        </div>
        <ul className="space-y-0.5 px-2 py-2 md:px-3">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  onClick={() => setMobileOpen(false)}
                  className={`block rounded-md px-3 py-2 text-sm font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
                    active ? "bg-blue-50 text-blue-800" : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`}
                >
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className="flex min-h-screen flex-1 flex-col">
        <header className="hidden items-center justify-between border-b border-slate-200 bg-white px-6 py-3 md:flex">
          <h1 className="text-sm font-semibold text-slate-700">
            {NAV_ITEMS.find((i) => i.href === pathname)?.label ?? "Governed Financial Analysis Agent"}
          </h1>
          <GovernanceStatusPill />
        </header>
        <main id="main-content" className="flex-1 px-4 py-6 md:px-8">
          <div className="mx-auto max-w-6xl">{children}</div>
        </main>
      </div>
    </div>
  );
}
