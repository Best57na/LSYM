import { SignIn } from "@clerk/nextjs";
import { Suspense } from "react";

export default function SignInPage() {
  return (
    <div className="flex min-h-screen items-center justify-center">
      {/* <SignIn> reads the URL (usePathname), which with Cache Components must stream
          inside Suspense so the rest of the page can be prerendered. */}
      <Suspense>
        <SignIn />
      </Suspense>
    </div>
  );
}
