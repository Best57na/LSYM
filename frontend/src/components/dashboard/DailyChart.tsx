"use client";

import { useState } from "react";

import { daysInMonth, formatBaht, formatBahtCompact, formatDay } from "@/lib/format";
import type { DailyTotal } from "@/types/api";

type DailyChartProps = {
  month: string;
  daily: DailyTotal[];
};

/** Spending per day of the month: one column per day, hover (or focus) for the amount. */
export function DailyChart({ month, daily }: DailyChartProps) {
  const [active, setActive] = useState<number | null>(null);
  const byDay = new Map(daily.map((d) => [Number(d.date.slice(8, 10)), d.total_satang]));
  const days = Array.from({ length: daysInMonth(month) }, (_, i) => i + 1);
  const max = Math.max(...daily.map((d) => d.total_satang), 1);
  const ticks = [max, max / 2];

  const activeTotal = active ? (byDay.get(active) ?? 0) : null;
  const activeDate = active ? `${month}-${String(active).padStart(2, "0")}` : null;

  return (
    <figure>
      <div className="relative h-48 pl-12">
        {/* Recessive grid: top and middle lines with compact labels, plus the baseline */}
        {ticks.map((tick) => (
          <div
            key={tick}
            className="absolute right-0 left-12 border-t border-dashed border-line"
            style={{ bottom: `${(tick / max) * 100}%` }}
          >
            <span className="absolute -top-2 -left-12 w-10 text-right text-[10px] text-muted">
              {formatBahtCompact(tick)}
            </span>
          </div>
        ))}
        <div className="absolute right-0 bottom-0 left-12 border-t border-line" />

        <div className="relative flex h-full items-end gap-0.5" onMouseLeave={() => setActive(null)}>
          {days.map((day) => {
            const total = byDay.get(day) ?? 0;
            return (
              <button
                key={day}
                type="button"
                className="group flex h-full flex-1 items-end focus-visible:outline-none"
                onMouseEnter={() => setActive(day)}
                onFocus={() => setActive(day)}
                onBlur={() => setActive(null)}
                aria-label={`${formatDay(`${month}-${String(day).padStart(2, "0")}`)}: ${formatBaht(total)}`}
              >
                <span
                  className={`w-full rounded-t-[4px] transition-colors ${
                    total ? "bg-brand-400 group-hover:bg-brand-600 group-focus-visible:bg-brand-600" : ""
                  } ${active === day ? "bg-brand-600" : ""}`}
                  style={{ height: total ? `${Math.max((total / max) * 100, 2)}%` : 0 }}
                />
              </button>
            );
          })}
        </div>

        {active !== null && activeDate && (
          <div
            role="status"
            className="pointer-events-none absolute -top-2 z-10 -translate-x-1/2 -translate-y-full rounded-lg bg-ink px-2.5 py-1.5 text-xs whitespace-nowrap text-white shadow-float"
            style={{ left: `calc(3rem + (100% - 3rem) * ${(active - 0.5) / days.length})` }}
          >
            <span className="text-white/70">{formatDay(activeDate)}</span>{" "}
            <span className="font-semibold">{formatBaht(activeTotal ?? 0)}</span>
          </div>
        )}
      </div>
      <div className="mt-2 flex justify-between pl-12 text-[10px] text-muted" aria-hidden>
        <span>1</span>
        <span>{Math.ceil(days.length / 2)}</span>
        <span>{days.length}</span>
      </div>
      <figcaption className="sr-only">Daily spending for {month}</figcaption>
    </figure>
  );
}
