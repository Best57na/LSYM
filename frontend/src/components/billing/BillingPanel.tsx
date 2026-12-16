"use client";

import { PricingTable } from "@clerk/nextjs";

import { ScanUsage } from "@/components/billing/ScanUsage";
import { Card, ErrorNote } from "@/components/ui/Card";
import { useApiQuery } from "@/lib/useApi";

/** Current plan and usage (from our backend), then Clerk's plans and checkout. */
export function BillingPanel() {
  const usage = useApiQuery("usage", (api, signal) => api.getUsage(signal));

  return (
    <div className="space-y-6">
      <Card title="This month">
        {usage.data ? (
          <ScanUsage usage={usage.data} />
        ) : usage.status === "error" ? (
          <ErrorNote message={usage.error} onRetry={usage.reload} />
        ) : (
          <div className="h-10 animate-pulse rounded-xl bg-canvas" aria-hidden />
        )}
      </Card>

      {/* Plans, prices and checkout are managed in the Clerk dashboard (Billing). */}
      <PricingTable highlightedPlan="pro" newSubscriptionRedirectUrl="/billing" />
    </div>
  );
}
