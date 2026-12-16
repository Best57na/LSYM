import type { Metadata } from "next";
import { Suspense } from "react";

import { ExpenseManager } from "@/components/expenses/ExpenseManager";
import { PageSkeleton } from "@/components/ui/PageSkeleton";

export const metadata: Metadata = {
  title: "Expenses | LSYM",
};

export default function Page() {
  return (
    // The page reads the current time (this month), so it renders per request.
    <Suspense fallback={<PageSkeleton title="Expenses" />}>
      <ExpenseManager />
    </Suspense>
  );
}
