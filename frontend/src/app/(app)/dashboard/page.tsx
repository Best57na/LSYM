import type { Metadata } from "next";
import { Suspense } from "react";

import { Dashboard } from "@/components/dashboard/Dashboard";
import { PageSkeleton } from "@/components/ui/PageSkeleton";

export const metadata: Metadata = {
  title: "Dashboard | LSYM",
};

export default function Page() {
  return (
    // The page reads the current time (this month), so it renders per request.
    <Suspense fallback={<PageSkeleton title="Dashboard" />}>
      <Dashboard />
    </Suspense>
  );
}
