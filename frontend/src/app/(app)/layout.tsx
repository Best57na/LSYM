import { AppNav } from "@/components/app/AppNav";

/** Shell for signed-in pages: top navigation + content. */
export default function AppLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <AppNav />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 pb-28 sm:px-6 sm:py-8 md:pb-8">
        {children}
      </main>
    </>
  );
}
