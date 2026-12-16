import { ScanLine } from "lucide-react";
import type { ReactNode } from "react";

import { CategoryBadge, CategoryIcon } from "@/components/expenses/CategoryBadge";
import { bankLabel } from "@/lib/banks";
import { getCategory } from "@/lib/categories";
import { formatBaht, formatDateTime } from "@/lib/format";
import type { Expense } from "@/types/api";

export function ExpenseRow({ expense, actions }: { expense: Expense; actions?: ReactNode }) {
  const title = expense.merchant || getCategory(expense.category).label;
  const meta = [formatDateTime(expense.occurred_at), bankLabel(expense.bank)].filter(Boolean);

  return (
    <li className="flex items-center gap-3 py-3">
      <CategoryIcon category={expense.category} />
      <div className="min-w-0 flex-1">
        <p className="flex items-center gap-1.5 truncate text-sm font-medium">
          <span className="truncate">{title}</span>
          {expense.source === "slip" && (
            <ScanLine className="h-3.5 w-3.5 shrink-0 text-brand-400" aria-label="From a slip" />
          )}
        </p>
        <p className="truncate text-xs text-muted">{meta.join(" · ")}</p>
      </div>
      <span className="hidden sm:block">
        <CategoryBadge category={expense.category} />
      </span>
      <span className="w-28 text-right text-sm font-semibold tabular-nums">
        −{formatBaht(expense.amount_satang)}
      </span>
      {actions}
    </li>
  );
}
