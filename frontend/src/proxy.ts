import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";

// App pages need a signed-in user. The backend still verifies every API call itself;
// this only saves a round trip by redirecting signed-out visitors to /sign-in early.
const isAppRoute = createRouteMatcher(["/dashboard(.*)", "/expenses(.*)", "/scan(.*)"]);

export default clerkMiddleware(async (auth, req) => {
  if (isAppRoute(req)) await auth.protect();
});

export const config = {
  matcher: [
    "/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)",
    "/(api|trpc)(.*)",
  ],
};
