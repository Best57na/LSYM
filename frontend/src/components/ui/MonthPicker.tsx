"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";

import { currentMonth, formatMonth, shiftMonth } from "@/lib/format";

type MonthPickerProps = {
  month: string;
  onChange: (month: string) => void;
};

export function MonthPicker({ month, onChange }: MonthPickerProps) {
  const isCurrent = month >= currentMonth();
  return (
    <div className="inline-flex items-center gap-1 rounded-xl bg-white p-1 ring-1 ring-line">
      <button
        type="button"
        onClick={() => onChange(shiftMonth(month, -1))}
        className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-brand-50 hover:text-brand-600"
        aria-label="Previous month"
      >
        <ChevronLeft className="h-4 w-4" />
      </button>
      <span className="min-w-32 text-center text-sm font-medium" aria-live="polite">
        {formatMonth(month)}
      </span>
      <button
        type="button"
        onClick={() => onChange(shiftMonth(month, 1))}
        disabled={isCurrent}
        className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-brand-50 hover:text-brand-600 disabled:pointer-events-none disabled:opacity-30"
        aria-label="Next month"
      >
        <ChevronRight className="h-4 w-4" />
      </button>
    </div>
  );
}
