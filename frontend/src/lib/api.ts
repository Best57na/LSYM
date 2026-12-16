import type {
  Expense,
  ExpenseCreate,
  ExpenseList,
  ExpenseSummary,
  ExpenseUpdate,
  HealthResponse,
  SlipScanResult,
  UsageResponse,
} from "@/types/api";
import type { CategoryId } from "@/types/api";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** An error response from the backend, with FastAPI's `detail` message when present. */
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type RequestOptions = {
  token?: string | null;
  method?: string;
  body?: BodyInit;
  json?: unknown;
  signal?: AbortSignal;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (options.token) headers.Authorization = `Bearer ${options.token}`;
  let body = options.body;
  if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  }

  const res = await fetch(`${API_URL}${path}`, {
    method: options.method ?? "GET",
    headers,
    body,
    signal: options.signal,
    cache: "no-store",
  });

  if (!res.ok) {
    throw new ApiError(res.status, await errorMessage(res));
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

async function errorMessage(res: Response): Promise<string> {
  try {
    const data: unknown = await res.json();
    if (data && typeof data === "object" && "detail" in data) {
      const detail = (data as { detail: unknown }).detail;
      if (typeof detail === "string") return detail;
      // FastAPI validation errors: [{ msg, loc }, ...]
      if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
    }
  } catch {
    // Not JSON: fall through to the generic message.
  }
  return `Request failed (HTTP ${res.status})`;
}

export function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return request("/health", { signal });
}

export type ListExpensesParams = {
  month: string;
  category?: CategoryId | null;
  limit?: number;
  offset?: number;
};

/** Backend calls that need the signed-in user's Clerk session token. */
export function createApiClient(getToken: () => Promise<string | null>) {
  const authed = async <T>(path: string, options: Omit<RequestOptions, "token"> = {}) =>
    request<T>(path, { ...options, token: await getToken() });

  return {
    listExpenses(params: ListExpensesParams, signal?: AbortSignal) {
      const query = new URLSearchParams({ month: params.month });
      if (params.category) query.set("category", params.category);
      if (params.limit) query.set("limit", String(params.limit));
      if (params.offset) query.set("offset", String(params.offset));
      return authed<ExpenseList>(`/expenses?${query}`, { signal });
    },
    getSummary(month: string, signal?: AbortSignal) {
      return authed<ExpenseSummary>(`/expenses/summary?month=${month}`, { signal });
    },
    createExpense(data: ExpenseCreate) {
      return authed<Expense>("/expenses", { method: "POST", json: data });
    },
    updateExpense(id: string, data: ExpenseUpdate) {
      return authed<Expense>(`/expenses/${id}`, { method: "PATCH", json: data });
    },
    deleteExpense(id: string) {
      return authed<void>(`/expenses/${id}`, { method: "DELETE" });
    },
    getUsage(signal?: AbortSignal) {
      return authed<UsageResponse>("/usage", { signal });
    },
    scanSlip(image: Blob, filename: string) {
      const form = new FormData();
      form.append("file", image, filename);
      return authed<SlipScanResult>("/slips/scan", { method: "POST", body: form });
    },
  };
}

export type ApiClient = ReturnType<typeof createApiClient>;
