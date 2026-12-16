"use client";

import { SignUp } from "@clerk/nextjs";
import { usePathname } from "next/navigation";

import { AuthShell } from "@/components/auth/AuthShell";
import { SignUpForm } from "@/components/auth/SignUpForm";

const SIGN_UP_PATH = "/sign-up";

/**
 * Our custom form handles email + password sign-up at /sign-up only. Deeper paths
 * (e.g. /sign-up/continue or /sign-up/sso-callback, reached when <SignIn> transfers a
 * Google login to a sign-up) belong to Clerk's own flow, so <SignUp> finishes them.
 */
export function SignUpRoutes() {
  const pathname = usePathname();

  if (pathname === SIGN_UP_PATH) {
    return (
      <AuthShell>
        <SignUpForm />
      </AuthShell>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <SignUp />
    </div>
  );
}
