import {
  ArrowDownIcon,
  ArrowPathIcon,
  ArrowUpIcon,
  CheckCircleIcon,
  ClockIcon,
  ExclamationTriangleIcon,
  MagnifyingGlassIcon,
  MinusCircleIcon,
  XCircleIcon,
  type IconProps,
} from "@/components/icons";

type Config = {
  label: string;
  icon: (props: IconProps) => React.ReactElement;
  className: string;
};

// Every status renders as icon + text, never color alone (CLAUDE.md
// section 12). Colors are muted/light-theme -- no saturated fills.
const STATUS_CONFIG: Record<string, Config> = {
  passed: { label: "Passed", icon: CheckCircleIcon, className: "bg-emerald-50 text-emerald-800 border-emerald-200" },
  ready: { label: "Ready", icon: CheckCircleIcon, className: "bg-emerald-50 text-emerald-800 border-emerald-200" },
  computed: { label: "Computed", icon: CheckCircleIcon, className: "bg-teal-50 text-teal-800 border-teal-200" },
  answered: { label: "Answered", icon: CheckCircleIcon, className: "bg-emerald-50 text-emerald-800 border-emerald-200" },
  favorable: { label: "Favorable", icon: ArrowUpIcon, className: "bg-emerald-50 text-emerald-800 border-emerald-200" },

  warning: { label: "Warning", icon: ExclamationTriangleIcon, className: "bg-amber-50 text-amber-800 border-amber-200" },
  review_required: { label: "Review required", icon: MagnifyingGlassIcon, className: "bg-amber-50 text-amber-800 border-amber-200" },
  abstained: { label: "Abstained — insufficient evidence", icon: ExclamationTriangleIcon, className: "bg-amber-50 text-amber-800 border-amber-200" },

  blocked: { label: "Blocked", icon: XCircleIcon, className: "bg-rose-50 text-rose-800 border-rose-200" },
  rejected: { label: "Rejected", icon: XCircleIcon, className: "bg-rose-50 text-rose-800 border-rose-200" },
  unfavorable: { label: "Unfavorable", icon: ArrowDownIcon, className: "bg-rose-50 text-rose-800 border-rose-200" },

  not_computable: { label: "Not computable", icon: MinusCircleIcon, className: "bg-slate-100 text-slate-700 border-slate-200" },
  not_applicable: { label: "Not applicable", icon: MinusCircleIcon, className: "bg-slate-100 text-slate-700 border-slate-200" },
  neutral: { label: "Neutral", icon: MinusCircleIcon, className: "bg-slate-100 text-slate-700 border-slate-200" },

  queued: { label: "Queued", icon: ClockIcon, className: "bg-slate-100 text-slate-700 border-slate-200" },
  scanning: { label: "Scanning", icon: ArrowPathIcon, className: "bg-sky-50 text-sky-800 border-sky-200" },
  validating: { label: "Validating", icon: ArrowPathIcon, className: "bg-sky-50 text-sky-800 border-sky-200" },
  extracting: { label: "Extracting", icon: ArrowPathIcon, className: "bg-sky-50 text-sky-800 border-sky-200" },
};

function humanize(raw: string): string {
  return raw
    .split(/[_-]/g)
    .filter(Boolean)
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");
}

export default function StatusBadge({ status, className = "" }: { status: string; className?: string }) {
  const key = (status || "").toLowerCase();
  const config = STATUS_CONFIG[key] ?? {
    label: humanize(key || "unknown"),
    icon: MinusCircleIcon,
    className: "bg-slate-100 text-slate-700 border-slate-200",
  };
  const Icon = config.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${config.className} ${className}`}
    >
      <Icon />
      {config.label}
    </span>
  );
}
