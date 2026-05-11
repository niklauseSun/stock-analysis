import type { ApiErrorResponse, RiskEvent } from "@/types/stock";

const DEFAULT_ERROR_MESSAGE = "风险事件服务暂时不可用，请稍后再试。";

export async function listStockRiskEvents(symbol: string): Promise<RiskEvent[]> {
  return requestJson<RiskEvent[]>(`/stocks/${encodeURIComponent(symbol)}/risk-events`, {
    cache: "no-store"
  });
}

export async function listWatchlistRiskEvents(): Promise<RiskEvent[]> {
  return requestJson<RiskEvent[]>("/watchlist/risk-events", {
    cache: "no-store"
  });
}

export function getFriendlyRiskErrorMessage(error: unknown) {
  if (error instanceof RiskApiError) {
    if (error.code === "STOCK_NOT_FOUND") {
      return "没有找到对应股票，请检查名称或代码。";
    }

    return error.message || DEFAULT_ERROR_MESSAGE;
  }

  return error instanceof Error ? error.message : DEFAULT_ERROR_MESSAGE;
}

class RiskApiError extends Error {
  constructor(
    message: string,
    readonly code?: string,
    readonly status?: number,
    readonly details?: unknown
  ) {
    super(message);
    this.name = "RiskApiError";
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, init);
  const payload = (await response.json().catch(() => null)) as T | ApiErrorResponse | null;

  if (!response.ok) {
    const errorPayload = payload as ApiErrorResponse | null;
    throw new RiskApiError(
      errorPayload?.error?.message ?? DEFAULT_ERROR_MESSAGE,
      errorPayload?.error?.code,
      response.status,
      errorPayload?.error?.details
    );
  }

  return payload as T;
}

function getApiBaseUrl() {
  const configuredUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";
  return configuredUrl.replace(/\/api\/v1\/?$/, "/api").replace(/\/$/, "");
}
