// Mirrors backend/app/schemas. Keep in sync when the backend changes.

// health.py
export type HealthResponse = {
  status: "ok";
  database: "ok" | "unreachable";
};

// category.py
export type CategoryId =
  | "food"
  | "transport"
  | "shopping"
  | "bills"
  | "health"
  | "entertainment"
  | "education"
  | "transfer"
  | "other";

// bank.py
export type BankCode =
  | "kbank"
  | "scb"
  | "bbl"
  | "ktb"
  | "bay"
  | "ttb"
  | "gsb"
  | "baac"
  | "kkp"
  | "cimb"
  | "uob"
  | "lhbank"
  | "truemoney"
  | "other";

// expense.py
export type ExpenseSource = "slip" | "manual";
export type CategorySource = "ai" | "history" | "user";

export type ExpenseInput = {
  amount_satang: number;
  /** ISO 8601 with an offset, e.g. 2026-12-10T12:30:00+07:00 */
  occurred_at: string;
  category: CategoryId;
  merchant: string | null;
  bank: BankCode | null;
  note: string | null;
};

export type ExpenseCreate = ExpenseInput & {
  source?: ExpenseSource;
  category_source?: CategorySource;
  reference?: string | null;
};

export type ExpenseUpdate = Partial<ExpenseInput>;

export type Expense = ExpenseInput & {
  id: string;
  currency: "THB";
  source: ExpenseSource;
  category_source: CategorySource;
  reference: string | null;
  created_at: string;
  updated_at: string;
};

export type ExpenseList = {
  items: Expense[];
  total: number;
};

export type CategoryTotal = {
  category: CategoryId;
  total_satang: number;
  count: number;
};

export type DailyTotal = {
  /** Bangkok calendar day, YYYY-MM-DD */
  date: string;
  total_satang: number;
};

export type ExpenseSummary = {
  month: string;
  total_satang: number;
  count: number;
  by_category: CategoryTotal[];
  daily: DailyTotal[];
};

// slip.py
export type SlipScanResult = {
  document_type: "bank_transfer_slip" | "receipt";
  amount_satang: number | null;
  occurred_at: string | null;
  bank: BankCode | null;
  merchant: string | null;
  reference: string | null;
  category: CategoryId;
  category_source: CategorySource;
  duplicate: boolean;
};

// usage.py
export type Plan = "free" | "pro";

export type UsageResponse = {
  plan: Plan;
  /** Bangkok calendar month, YYYY-MM */
  month: string;
  scans_used: number;
  /** Scans allowed this month; null means no limit (Pro) */
  scans_limit: number | null;
};
