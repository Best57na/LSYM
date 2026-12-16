"use client";

import { useAuth } from "@clerk/nextjs";
import { useCallback, useEffect, useMemo, useState } from "react";

import { createApiClient, type ApiClient } from "@/lib/api";

/** The backend client, authenticated with the current Clerk session. */
export function useApi(): ApiClient {
  const { getToken } = useAuth();
  return useMemo(() => createApiClient(() => getToken()), [getToken]);
}

type Settled<T> = { key: string; data: T | null; error: string | null };

/**
 * Run `load` whenever `key` changes, cancelling the previous request.
 * Keeps the last data while reloading so the page doesn't flash empty.
 */
export function useApiQuery<T>(
  key: string,
  load: (api: ApiClient, signal: AbortSignal) => Promise<T>,
) {
  const api = useApi();
  const [version, setVersion] = useState(0);
  const [settled, setSettled] = useState<Settled<T>>({ key: "", data: null, error: null });
  const requestKey = `${key}#${version}`;

  useEffect(() => {
    const controller = new AbortController();
    load(api, controller.signal)
      .then((data) => setSettled({ key: requestKey, data, error: null }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const error = err instanceof Error ? err.message : String(err);
        setSettled((prev) => ({ key: requestKey, data: prev.data, error }));
      });
    return () => controller.abort();
    // `load` is usually an inline function: `requestKey` says when to refetch.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api, requestKey]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  // Loading until the latest request settles; the previous data stays visible meanwhile.
  const status: "loading" | "success" | "error" =
    settled.key !== requestKey ? "loading" : settled.error ? "error" : "success";
  return { status, data: settled.data, error: settled.error ?? "", reload };
}
