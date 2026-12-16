import type { Metadata } from "next";
import { Suspense } from "react";

import { BillingPanel } from "@/components/billing/BillingPanel";
import { PageSkeleton } from "@/components/ui/PageSkeleton";

export const metadata: Metadata = {
  title: "Plan & billing | LSYM",
};

export default function BillingPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">Plan & billing</h1>
        <p className="mt-1 text-sm text-muted">
          Free includes 30 slip scans a month. Pro removes the limit. Cancel any time.
        </p>
      </div>
      <Suspense fallback={<PageSkeleton title="" />}>
        <BillingPanel />
      </Suspense>
    </div>
  );
}
