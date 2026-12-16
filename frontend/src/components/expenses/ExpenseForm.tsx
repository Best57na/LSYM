"use client";

import { useState, type FormEvent, type ReactNode } from "react";

import { Button } from "@/components/ui/Button";
import { Field, Input, Select } from "@/components/ui/form";
import { BANKS } from "@/lib/banks";
import { CATEGORIES } from "@/lib/categories";
import { fromBangkokInput, parseBahtToSatang, satangToInput, toBangkokInput } from "@/lib/format";
import type { BankCode, CategoryId, ExpenseInput } from "@/types/api";

export type ExpenseFormValues = Partial<ExpenseInput>;

type ExpenseFormProps = {
  initial?: ExpenseFormValues;
  submitLabel: string;
  onSubmit: (values: ExpenseInput) => Promise<void>;
  onCancel?: () => void;
  /** Rendered under a field, e.g. "Suggested by AI" next to the category. */
  hints?: Partial<Record<"amount" | "occurred_at" | "category", ReactNode>>;
};

type Errors = Partial<Record<"amount" | "occurred_at" | "form", string>>;

export function ExpenseForm({ initial = {}, submitLabel, onSubmit, onCancel, hints = {} }: ExpenseFormProps) {
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const amount = parseBahtToSatang(String(data.get("amount") ?? ""));
    const occurredAt = String(data.get("occurred_at") ?? "");

    const next: Errors = {};
    if (amount === null) next.amount = "Enter an amount greater than 0, e.g. 125.50";
    if (!occurredAt) next.occurred_at = "Pick the date and time of the payment";
    setErrors(next);
    if (amount === null || !occurredAt) return;

    const text = (name: string) => String(data.get(name) ?? "").trim() || null;
    setBusy(true);
    try {
      await onSubmit({
        amount_satang: amount,
        occurred_at: fromBangkokInput(occurredAt),
        category: String(data.get("category")) as CategoryId,
        merchant: text("merchant"),
        bank: (text("bank") as BankCode | null) ?? null,
        note: text("note"),
      });
    } catch (err) {
      setErrors({ form: err instanceof Error ? err.message : "Could not save the expense" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field id="amount" label="Amount (฿)" error={errors.amount}>
          <Input
            id="amount"
            name="amount"
            inputMode="decimal"
            autoComplete="off"
            placeholder="0.00"
            defaultValue={initial.amount_satang ? satangToInput(initial.amount_satang) : ""}
            invalid={!!errors.amount}
          />
          {hints.amount}
        </Field>
        <Field id="occurred_at" label="Date & time" error={errors.occurred_at}>
          <Input
            id="occurred_at"
            name="occurred_at"
            type="datetime-local"
            defaultValue={toBangkokInput(initial.occurred_at ?? new Date().toISOString())}
            invalid={!!errors.occurred_at}
          />
          {hints.occurred_at}
        </Field>
      </div>

      <Field id="category" label="Category">
        <Select id="category" name="category" defaultValue={initial.category ?? "food"}>
          {CATEGORIES.map((c) => (
            <option key={c.id} value={c.id}>
              {c.label} · {c.labelTh}
            </option>
          ))}
        </Select>
        {hints.category}
      </Field>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field id="merchant" label="Paid to">
          <Input
            id="merchant"
            name="merchant"
            maxLength={120}
            placeholder="Shop or person"
            defaultValue={initial.merchant ?? ""}
          />
        </Field>
        <Field id="bank" label="Paid from">
          <Select id="bank" name="bank" defaultValue={initial.bank ?? ""}>
            <option value="">Not specified</option>
            {BANKS.map((b) => (
              <option key={b.code} value={b.code}>
                {b.label}
              </option>
            ))}
          </Select>
        </Field>
      </div>

      <Field id="note" label="Note">
        <Input id="note" name="note" maxLength={500} placeholder="Optional" defaultValue={initial.note ?? ""} />
      </Field>

      {errors.form && (
        <p role="alert" className="rounded-xl bg-rose/10 px-4 py-3 text-sm text-rose">
          {errors.form}
        </p>
      )}

      <div className="flex justify-end gap-2 pt-2">
        {onCancel && (
          <Button type="button" variant="secondary" onClick={onCancel} disabled={busy}>
            Cancel
          </Button>
        )}
        <Button type="submit" loading={busy}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
