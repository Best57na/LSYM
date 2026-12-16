"use client";

import {
  CircleCheck,
  History,
  LoaderCircle,
  Rocket,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import { useEffect, useState } from "react";

import { ScanUsage } from "@/components/billing/ScanUsage";
import { ExpenseForm } from "@/components/expenses/ExpenseForm";
import { SlipDropzone } from "@/components/scan/SlipDropzone";
import { Button } from "@/components/ui/Button";
import { ButtonLink } from "@/components/ui/ButtonLink";
import { Card, ErrorNote } from "@/components/ui/Card";
import { ApiError } from "@/lib/api";
import { formatBaht } from "@/lib/format";
import { ImageError, prepareSlipImage } from "@/lib/image";
import { useApi, useApiQuery } from "@/lib/useApi";
import type { Expense, SlipScanResult } from "@/types/api";

type State =
  | { step: "pick"; error?: string; limitReached?: boolean }
  | { step: "scanning"; preview: string }
  | { step: "review"; preview: string | null; scan: SlipScanResult | null; error?: string }
  | { step: "saved"; expense: Expense };

export function SlipScanner() {
  const api = useApi();
  const [state, setState] = useState<State>({ step: "pick" });
  const usage = useApiQuery("usage", (api, signal) => api.getUsage(signal));

  // Free the preview's object URL when it is no longer shown.
  const preview = "preview" in state ? state.preview : null;
  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  async function scan(file: File) {
    let image: Blob;
    try {
      image = await prepareSlipImage(file);
    } catch (err) {
      setState({ step: "pick", error: err instanceof ImageError ? err.message : "Could not open the image." });
      return;
    }
    const url = URL.createObjectURL(image);
    setState({ step: "scanning", preview: url });
    try {
      const result = await api.scanSlip(image, "slip.jpg");
      setState({ step: "review", preview: url, scan: result });
    } catch (err) {
      // 402: the free plan's monthly scans are used up.
      if (err instanceof ApiError && err.status === 402) {
        setState({ step: "pick", error: err.message, limitReached: true });
        return;
      }
      const message =
        err instanceof ApiError ? err.message : "Could not reach the server. Check your connection.";
      // Let the user type the expense in by hand instead of starting over.
      setState({ step: "review", preview: url, scan: null, error: message });
    } finally {
      usage.reload();
    }
  }

  const reset = () => setState({ step: "pick" });

  if (state.step === "saved") {
    return (
      <Card>
        <div className="flex flex-col items-center gap-3 py-10 text-center">
          <CircleCheck className="h-12 w-12 text-income" aria-hidden />
          <p className="text-lg font-semibold">Saved {formatBaht(state.expense.amount_satang)}</p>
          <p className="text-sm text-muted">{state.expense.merchant ?? "Your expense"} is in your list.</p>
          <div className="mt-2 flex gap-2">
            <Button variant="secondary" onClick={reset}>
              Scan another
            </Button>
            <ButtonLink href="/dashboard">Go to dashboard</ButtonLink>
          </div>
        </div>
      </Card>
    );
  }

  if (state.step === "pick") {
    return (
      <div className="space-y-4">
        {usage.data && <ScanUsage usage={usage.data} compact />}
        {state.limitReached ? (
          <Card>
            <div className="flex flex-col items-center gap-3 py-6 text-center">
              <Rocket className="h-10 w-10 text-brand-600" aria-hidden />
              <p className="max-w-md text-sm text-muted">{state.error}</p>
              <ButtonLink href="/billing">See Pro</ButtonLink>
            </div>
          </Card>
        ) : (
          <>
            {state.error && <ErrorNote message={state.error} />}
            <SlipDropzone onFile={scan} />
          </>
        )}
        <p className="flex items-center justify-center gap-2 text-xs text-muted">
          <ShieldCheck className="h-4 w-4" aria-hidden />
          Your slip image is read once and never stored. Account numbers are never saved.
        </p>
        <p className="text-center text-sm">
          <button
            type="button"
            className="font-medium text-brand-600 hover:underline"
            onClick={() => setState({ step: "review", preview: null, scan: null })}
          >
            No slip? Add an expense by hand
          </button>
        </p>
      </div>
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-5">
      {state.preview && (
        <div className="lg:col-span-2">
          <div className="relative overflow-hidden rounded-3xl bg-white p-3 shadow-card ring-1 ring-line/60">
            {/* eslint-disable-next-line @next/next/no-img-element -- local blob preview */}
            <img src={state.preview} alt="Uploaded slip" className="mx-auto max-h-[70vh] rounded-2xl object-contain" />
            {state.step === "scanning" && (
              <div className="absolute inset-0 grid place-items-center bg-white/70 backdrop-blur-sm">
                <p className="flex items-center gap-2 font-medium text-brand-700" role="status">
                  <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden />
                  Reading your slip…
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      <div className={state.preview ? "lg:col-span-3" : "lg:col-span-5"}>
        {state.step === "scanning" ? (
          <Card title="Reading your slip">
            <div className="space-y-3" aria-hidden>
              {[0, 1, 2, 3].map((i) => (
                <div key={i} className="h-12 animate-pulse rounded-xl bg-canvas" />
              ))}
            </div>
          </Card>
        ) : (
          <ReviewForm
            scan={state.scan}
            error={state.error}
            onCancel={reset}
            onSave={async (values) => {
              const expense = await api.createExpense({
                ...values,
                source: state.scan ? "slip" : "manual",
                // Changing the suggested category makes it the user's choice.
                category_source:
                  state.scan && values.category === state.scan.category ? state.scan.category_source : "user",
                reference: state.scan?.reference ?? null,
              });
              setState({ step: "saved", expense });
            }}
          />
        )}
      </div>
    </div>
  );
}

function ReviewForm({
  scan,
  error,
  onSave,
  onCancel,
}: {
  scan: SlipScanResult | null;
  error?: string;
  onSave: Parameters<typeof ExpenseForm>[0]["onSubmit"];
  onCancel: () => void;
}) {
  const missing = scan && (!scan.amount_satang || !scan.occurred_at);

  return (
    <Card title={scan ? "Check the details" : "Add expense"}>
      <div className="mb-4 space-y-3">
        {error && <ErrorNote message={`${error} You can fill in the details yourself.`} />}
        {scan?.duplicate && (
          <Notice icon={TriangleAlert} tone="warn">
            You already saved this slip. Saving it again will be rejected.
          </Notice>
        )}
        {missing && (
          <Notice icon={TriangleAlert} tone="warn">
            Some details weren&apos;t readable. Please fill in the empty fields.
          </Notice>
        )}
        {scan && !missing && !scan.duplicate && (
          <Notice icon={Sparkles} tone="info">
            Filled in from your {scan.document_type === "receipt" ? "receipt" : "slip"}. Check it, then
            save.
          </Notice>
        )}
      </div>
      <ExpenseForm
        initial={
          scan
            ? {
                amount_satang: scan.amount_satang ?? undefined,
                occurred_at: scan.occurred_at ?? undefined,
                category: scan.category,
                merchant: scan.merchant,
                bank: scan.bank,
              }
            : {}
        }
        submitLabel="Save expense"
        onCancel={onCancel}
        onSubmit={onSave}
        hints={
          scan
            ? {
                category: (
                  <p className="mt-1.5 flex items-center gap-1.5 text-xs text-brand-600">
                    {scan.category_source === "history" ? (
                      <>
                        <History className="h-3.5 w-3.5" aria-hidden />
                        Same category as last time you paid {scan.merchant}
                      </>
                    ) : (
                      <>
                        <Sparkles className="h-3.5 w-3.5" aria-hidden />
                        Suggested by AI
                      </>
                    )}
                  </p>
                ),
              }
            : {}
        }
      />
    </Card>
  );
}

function Notice({
  icon: Icon,
  tone,
  children,
}: {
  icon: typeof Sparkles;
  tone: "info" | "warn";
  children: React.ReactNode;
}) {
  const styles = tone === "warn" ? "bg-expense/10 text-ink" : "bg-brand-50 text-brand-800";
  return (
    <p className={`flex items-start gap-2 rounded-xl px-4 py-3 text-sm ${styles}`}>
      <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${tone === "warn" ? "text-expense" : ""}`} aria-hidden />
      <span>{children}</span>
    </p>
  );
}
