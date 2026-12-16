/** Placeholder while a signed-in page streams in. */
export function PageSkeleton({ title }: { title: string }) {
  return (
    <div className="space-y-6" aria-busy>
      <h1 className="text-2xl font-semibold text-ink">{title}</h1>
      <div className="grid gap-4 lg:grid-cols-3">
        {[0, 1, 2].map((i) => (
          <div key={i} className="h-32 animate-pulse rounded-2xl bg-white shadow-card" />
        ))}
      </div>
      <div className="h-72 animate-pulse rounded-2xl bg-white shadow-card" />
    </div>
  );
}
