import type { Metadata } from "next";
import { Suspense } from "react";

import { SlipScanner } from "@/components/scan/SlipScanner";
import { PageSkeleton } from "@/components/ui/PageSkeleton";

export const metadata: Metadata = {
  title: "Scan slip | LSYM",
};

export default function ScanPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">Scan a slip</h1>
        <p className="mt-1 text-sm text-muted">
          Upload a transfer slip or receipt. AI reads the amount, date, bank and recipient and
          suggests a category. You confirm before anything is saved.
        </p>
      </div>
      <Suspense fallback={<PageSkeleton title="" />}>
        <SlipScanner />
      </Suspense>
    </div>
  );
}
