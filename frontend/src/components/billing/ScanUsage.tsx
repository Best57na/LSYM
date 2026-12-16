import { Infinity as InfinityIcon, Rocket } from "lucide-react";
import Link from "next/link";

import type { UsageResponse } from "@/types/api";

/** "12 of 30 free scans used this month", with a bar; or "Unlimited scans" on Pro. */
export function ScanUsage({ usage, compact = false }: { usage: UsageResponse; compact?: boolean }) {
  if (usage.scans_limit === null) {
    return (
      <p className="flex items-center gap-2 text-sm text-muted">
        <span className="bg-brand-gradient rounded-full px-2.5 py-0.5 text-xs font-semibold text-white">
          Pro
        </span>
        <InfinityIcon className="h-4 w-4" aria-hidden />
        Unlimited slip scans
      </p>
    );
  }

  const { scans_used: used, scans_limit: limit } = usage;
  const left = Math.max(limit - used, 0);
  const percent = Math.min((used / limit) * 100, 100);
  const tone = left === 0 ? "bg-rose" : left <= 5 ? "bg-expense" : "bg-brand-500";

  return (
    <div className={compact ? "space-y-1.5" : "space-y-2"}>
      <div className="flex items-baseline justify-between gap-3 text-sm">
        <p className="text-muted">
          <span className="font-semibold text-ink">{used}</span> of {limit} free scans used this
          month
        </p>
        {compact && (
          <Link
            href="/billing"
            className="flex shrink-0 items-center gap-1 font-medium text-brand-600 hover:underline"
          >
            <Rocket className="h-3.5 w-3.5" aria-hidden />
            Go unlimited
          </Link>
        )}
      </div>
      <div
        role="progressbar"
        aria-label="Free scans used this month"
        aria-valuemin={0}
        aria-valuemax={limit}
        aria-valuenow={used}
        className="h-2 overflow-hidden rounded-full bg-canvas"
      >
        <div className={`h-full rounded-full ${tone}`} style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}
