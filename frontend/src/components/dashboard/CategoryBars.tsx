import { getCategory } from "@/lib/categories";
import { formatBaht } from "@/lib/format";
import type { CategoryTotal } from "@/types/api";

/**
 * Spending per category as horizontal bars. One series, so one color: the category
 * name is the label, never the hue. Bars share one scale (the largest category).
 */
export function CategoryBars({ totals, grandTotal }: { totals: CategoryTotal[]; grandTotal: number }) {
  const max = Math.max(...totals.map((t) => t.total_satang), 1);

  return (
    <ul className="space-y-3.5">
      {totals.map((t) => {
        const { label, icon: Icon } = getCategory(t.category);
        const share = grandTotal ? Math.round((t.total_satang / grandTotal) * 100) : 0;
        return (
          <li key={t.category}>
            <div className="mb-1.5 flex items-center gap-2 text-sm">
              <Icon className="h-4 w-4 shrink-0 text-muted" aria-hidden />
              <span className="flex-1 truncate font-medium">{label}</span>
              <span className="text-xs text-muted">{share}%</span>
              <span className="w-28 text-right font-semibold tabular-nums">
                {formatBaht(t.total_satang)}
              </span>
            </div>
            <div className="h-2 rounded-full bg-canvas" aria-hidden>
              <div
                className="h-2 rounded-full bg-brand-500"
                style={{ width: `${Math.max((t.total_satang / max) * 100, 1.5)}%` }}
                title={`${label}: ${formatBaht(t.total_satang)} · ${t.count} expenses`}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
