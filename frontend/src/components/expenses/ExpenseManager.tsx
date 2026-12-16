"use client";

import { Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { ExpenseForm } from "@/components/expenses/ExpenseForm";
import { ExpenseRow } from "@/components/expenses/ExpenseRow";
import { Button } from "@/components/ui/Button";
import { Card, ErrorNote } from "@/components/ui/Card";
import { Select } from "@/components/ui/form";
import { Modal } from "@/components/ui/Modal";
import { MonthPicker } from "@/components/ui/MonthPicker";
import { CATEGORIES } from "@/lib/categories";
import { currentMonth, formatBaht } from "@/lib/format";
import { useApi, useApiQuery } from "@/lib/useApi";
import type { CategoryId, Expense } from "@/types/api";

const PAGE_SIZE = 20;

type Editing = { mode: "create" } | { mode: "edit"; expense: Expense } | null;

export function ExpenseManager() {
  const api = useApi();
  const [month, setMonth] = useState(currentMonth);
  const [category, setCategory] = useState<CategoryId | "">("");
  const [limit, setLimit] = useState(PAGE_SIZE);
  const [editing, setEditing] = useState<Editing>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const list = useApiQuery(`expenses:${month}:${category}:${limit}`, (client, signal) =>
    client.listExpenses({ month, category: category || null, limit }, signal),
  );

  function changeFilter(update: () => void) {
    update();
    setLimit(PAGE_SIZE);
  }

  async function remove(expense: Expense) {
    const name = expense.merchant ?? "this expense";
    if (!window.confirm(`Delete ${name} (${formatBaht(expense.amount_satang)})?`)) return;
    setActionError(null);
    try {
      await api.deleteExpense(expense.id);
      list.reload();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Could not delete the expense");
    }
  }

  const items = list.data?.items ?? [];
  const pageTotal = items.reduce((sum, e) => sum + e.amount_satang, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold text-ink">Expenses</h1>
        <Button onClick={() => setEditing({ mode: "create" })}>
          <Plus className="h-4 w-4" aria-hidden />
          Add expense
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <MonthPicker month={month} onChange={(m) => changeFilter(() => setMonth(m))} />
        <div className="w-56">
          <Select
            aria-label="Filter by category"
            value={category}
            onChange={(e) => changeFilter(() => setCategory(e.target.value as CategoryId | ""))}
          >
            <option value="">All categories</option>
            {CATEGORIES.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </Select>
        </div>
      </div>

      {list.status === "error" && <ErrorNote message={list.error} onRetry={list.reload} />}
      {actionError && <ErrorNote message={actionError} />}

      <Card
        title={list.data ? `${list.data.total} expenses` : "Loading…"}
        action={
          list.data && list.data.total > 0 && list.data.total === items.length ? (
            <span className="text-sm font-semibold tabular-nums">{formatBaht(pageTotal)}</span>
          ) : null
        }
      >
        {list.data && items.length === 0 && (
          <p className="py-10 text-center text-sm text-muted">No expenses match these filters.</p>
        )}
        <ul className="divide-y divide-line" aria-busy={list.status === "loading"}>
          {items.map((expense) => (
            <ExpenseRow
              key={expense.id}
              expense={expense}
              actions={
                <span className="flex shrink-0 gap-1">
                  <IconButton label="Edit" onClick={() => setEditing({ mode: "edit", expense })}>
                    <Pencil className="h-4 w-4" />
                  </IconButton>
                  <IconButton label="Delete" onClick={() => remove(expense)}>
                    <Trash2 className="h-4 w-4" />
                  </IconButton>
                </span>
              }
            />
          ))}
        </ul>
        {list.data && list.data.total > items.length && (
          <div className="mt-4 flex justify-center">
            <Button
              variant="secondary"
              loading={list.status === "loading"}
              onClick={() => setLimit((l) => Math.min(l + PAGE_SIZE, 100))}
              disabled={limit >= 100}
            >
              Show more
            </Button>
          </div>
        )}
      </Card>

      <Modal
        open={editing !== null}
        title={editing?.mode === "edit" ? "Edit expense" : "Add expense"}
        onClose={() => setEditing(null)}
      >
        {editing && (
          <ExpenseForm
            key={editing.mode === "edit" ? editing.expense.id : "new"}
            initial={editing.mode === "edit" ? editing.expense : {}}
            submitLabel={editing.mode === "edit" ? "Save changes" : "Add expense"}
            onCancel={() => setEditing(null)}
            onSubmit={async (values) => {
              if (editing.mode === "edit") {
                await api.updateExpense(editing.expense.id, values);
              } else {
                await api.createExpense({ ...values, source: "manual", category_source: "user" });
              }
              setEditing(null);
              list.reload();
            }}
          />
        )}
      </Modal>
    </div>
  );
}

function IconButton({
  label,
  onClick,
  children,
}: {
  label: string;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={label}
      className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-canvas hover:text-brand-600"
    >
      {children}
    </button>
  );
}
