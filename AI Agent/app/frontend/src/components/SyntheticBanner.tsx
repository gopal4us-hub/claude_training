import { InformationCircleIcon } from "@/components/icons";

/**
 * CLAUDE.md section 12 requires a visible synthetic-data banner whenever the
 * loaded data is the bundled sample/demo data. Callers decide `visible` by
 * checking whether any known entity name contains "SYNTHETIC".
 */
export default function SyntheticBanner({ visible }: { visible: boolean }) {
  if (!visible) return null;
  return (
    <div
      role="status"
      className="mb-4 flex items-start gap-2 rounded-md border border-teal-200 bg-teal-50 px-3 py-2 text-sm text-teal-900"
    >
      <InformationCircleIcon className="mt-0.5 text-teal-700" />
      <p>
        <span className="font-semibold">Synthetic demo data.</span> This session includes the bundled sample
        financial statements, which contain synthetic dummy data only. They must never be treated as a real
        company or used for any financial decision.
      </p>
    </div>
  );
}
