"use client";

import { CalendarDays, ReceiptText, ScanLine, TrendingDown, TrendingUp } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { CategoryBars } from "@/components/dashboard/CategoryBars";
import { DailyChart } from "@/components/dashboard/DailyChart";
import { ExpenseRow } from "@/components/expenses/ExpenseRow";
import { ButtonLink } from "@/components/ui/ButtonLink";
import { Card, ErrorNote } from "@/components/ui/Card";
import { MonthPicker } from "@/components/ui/MonthPicker";
import { getCategory } from "@/lib/categories";
import { currentMonth, daysInMonth, formatBaht, formatMonth, shiftMonth } from "@/lib/format";
import { useApiQuery } from "@/lib/useApi";
import type { ExpenseSummary } from "@/types/api";

export function Dashboard() {
  const [month, setMonth] = useState(currentMonth);

  const summary = useApiQuery(`summary:${month}`, async (api, signal) => {
    const [current, previous] = await Promise.all([
      api.getSummary(month, signal),
      api.getSummary(shiftMonth(month, -1), signal),
    ]);
    return { current, previous };
  });
  const recent = useApiQuery(`recent:${month}`, (api, signal) =>
    api.listExpenses({ month, limit: 5 }, signal),
  );

  const data = summary.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold text-ink">Dashboard</h1>
        <div className="flex items-center gap-2">
          <MonthPicker month={month} onChange={setMonth} />
          <ButtonLink href="/scan" className="hidden sm:inline-flex">
            <ScanLine className="h-4 w-4" aria-hidden />
            Scan slip
          </ButtonLink>
        </div>
      </div>

      {summary.status === "error" && <ErrorNote message={summary.error} onRetry={summary.reload} />}

      <div className="grid gap-4 lg:grid-cols-3">
        <SpendCard month={month} data={data} />
        <div className="grid grid-cols-2 gap-4 lg:col-span-2">
          <StatTile
            icon={CalendarDays}
            label="Daily average"
            value={data ? formatBaht(dailyAverage(data.current)) : null}
          />
          <StatTile
            icon={ReceiptText}
            label="Top category"
            value={
              data
                ? data.current.by_category[0]
                  ? getCategory(data.current.by_category[0].category).label
                  : "—"
                : null
            }
            hint={data?.current.by_category[0] ? formatBaht(data.current.by_category[0].total_satang) : undefined}
          />
        </div>
      </div>

      {data && data.current.count === 0 ? (
        <EmptyState month={month} />
      ) : (
        <div className="grid gap-4 lg:grid-cols-5">
          <Card title="Spending by day" className="lg:col-span-3">
            {data ? <DailyChart month={month} daily={data.current.daily} /> : <Skeleton className="h-52" />}
          </Card>
          <Card title="By category" className="lg:col-span-2">
            {data ? (
              <CategoryBars totals={data.current.by_category} grandTotal={data.current.total_satang} />
            ) : (
              <Skeleton className="h-52" />
            )}
          </Card>
          <Card
            title="Latest expenses"
            className="lg:col-span-5"
            action={
              <Link href="/expenses" className="text-sm font-medium text-brand-600 hover:underline">
                See all
              </Link>
            }
          >
            {recent.status === "error" && <ErrorNote message={recent.error} onRetry={recent.reload} />}
            {recent.data ? (
              <ul className="divide-y divide-line">
                {recent.data.items.map((expense) => (
                  <ExpenseRow key={expense.id} expense={expense} />
                ))}
              </ul>
            ) : (
              recent.status === "loading" && <Skeleton className="h-40" />
            )}
          </Card>
        </div>
      )}
    </div>
  );
}

function dailyAverage(summary: ExpenseSummary): number {
  // For the month in progress, average over the days so far, not the whole month.
  const isCurrent = summary.month === currentMonth();
  const today = Number(
    new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Bangkok", day: "numeric" }).format(new Date()),
  );
  const days = isCurrent ? today : daysInMonth(summary.month);
  return Math.round(summary.total_satang / Math.max(days, 1));
}

function SpendCard({
  month,
  data,
}: {
  month: string;
  data: { current: ExpenseSummary; previous: ExpenseSummary } | null;
}) {
  const change =
    data && data.previous.total_satang > 0
      ? Math.round(((data.current.total_satang - data.previous.total_satang) / data.previous.total_satang) * 100)
      : null;

  return (
    <div className="bg-brand-gradient rounded-2xl p-5 text-white shadow-card">
      <p className="text-xs font-medium text-white/80">Spent in {formatMonth(month)}</p>
      <p className="mt-1 text-3xl font-semibold tracking-tight tabular-nums">
        {data ? formatBaht(data.current.total_satang) : "…"}
      </p>
      <div className="mt-6 flex items-end justify-between text-xs text-white/90">
        <span>{data ? `${data.current.count} expenses` : ""}</span>
        {change !== null && (
          <span className="flex items-center gap-1 font-semibold">
            {change > 0 ? <TrendingUp className="h-3.5 w-3.5" /> : <TrendingDown className="h-3.5 w-3.5" />}
            {change > 0 ? "+" : ""}
            {change}% vs last month
          </span>
        )}
      </div>
    </div>
  );
}

function StatTile({
  icon: Icon,
  label,
  value,
  hint,
}: {
  icon: typeof CalendarDays;
  label: string;
  value: string | null;
  hint?: string;
}) {
  return (
    <div className="rounded-2xl bg-white p-5 shadow-card ring-1 ring-line/60">
      <p className="flex items-center gap-2 text-xs font-medium text-muted">
        <Icon className="h-4 w-4" aria-hidden />
        {label}
      </p>
      <p className="mt-2 truncate text-xl font-semibold tabular-nums">{value ?? "…"}</p>
      {hint && <p className="mt-0.5 text-xs text-muted tabular-nums">{hint}</p>}
    </div>
  );
}

function EmptyState({ month }: { month: string }) {
  return (
    <Card>
      <div className="flex flex-col items-center gap-3 py-10 text-center">
        <span className="grid h-12 w-12 place-items-center rounded-2xl bg-brand-50 text-brand-600">
          <ScanLine className="h-6 w-6" aria-hidden />
        </span>
        <p className="font-semibold">No expenses in {formatMonth(month)}</p>
        <p className="max-w-sm text-sm text-muted">
          Upload a bank transfer slip or receipt and LSYM fills in the amount, date and category
          for you.
        </p>
        <ButtonLink href="/scan">Scan your first slip</ButtonLink>
      </div>
    </Card>
  );
}

function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-xl bg-canvas ${className}`} aria-hidden />;
}
