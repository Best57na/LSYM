import { getCategory } from "@/lib/categories";
import type { CategoryId } from "@/types/api";

export function CategoryIcon({ category }: { category: CategoryId }) {
  const { icon: Icon } = getCategory(category);
  return (
    <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-canvas text-brand-500">
      <Icon className="h-4 w-4" aria-hidden />
    </span>
  );
}

export function CategoryBadge({ category }: { category: CategoryId }) {
  return (
    <span className="rounded-md bg-brand-50 px-2 py-0.5 text-xs font-medium text-brand-700">
      {getCategory(category).label}
    </span>
  );
}
