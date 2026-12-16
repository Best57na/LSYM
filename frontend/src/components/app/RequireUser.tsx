import { auth } from "@clerk/nextjs/server";
import type { ReactNode } from "react";

/**
 * Server-side gate for signed-in pages: redirects signed-out visitors to /sign-in.
 * The backend verifies the session token on every API call as well; this only
 * keeps signed-out visitors from seeing an empty app shell.
 */
export async function RequireUser({ children }: { children: ReactNode }) {
  await auth.protect();
  return children;
}
