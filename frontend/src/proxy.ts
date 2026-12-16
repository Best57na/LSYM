import { clerkMiddleware } from "@clerk/nextjs/server";

// Makes the Clerk session available to auth() on the server. Access checks live in the
// pages and layouts that need them (see components/app/RequireUser.tsx), not in path rules.
export default clerkMiddleware();

export const config = {
  matcher: [
    "/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)",
    "/(api|trpc)(.*)",
  ],
};
