import type { Metadata } from "next";
import { Suspense } from "react";

import { SignUpRoutes } from "@/components/auth/SignUpRoutes";

export const metadata: Metadata = {
  title: "Create your account | LSYM",
};

export default function SignUpPage() {
  return (
    // SignUpRoutes reads the URL (usePathname), which with Cache Components must stream
    // inside Suspense so the rest of the page can be prerendered.
    <Suspense>
      <SignUpRoutes />
    </Suspense>
  );
}
