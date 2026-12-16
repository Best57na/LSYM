import { Suspense } from "react";

import { AppNav } from "@/components/app/AppNav";
import { RequireUser } from "@/components/app/RequireUser";
import { PageSkeleton } from "@/components/ui/PageSkeleton";

/** Shell for signed-in pages: top navigation + content. */
export default function AppLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <AppNav />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 pb-28 sm:px-6 sm:py-8 md:pb-8">
        {/* Reading the session is per request, so it streams inside Suspense. */}
        <Suspense fallback={<PageSkeleton title="" />}>
          <RequireUser>{children}</RequireUser>
        </Suspense>
      </main>
    </>
  );
}
