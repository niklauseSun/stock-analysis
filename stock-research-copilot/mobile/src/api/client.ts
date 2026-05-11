import type {
  ApiErrorResponse,
  DailyReportResponse,
  StockAnalysisRequest,
  StockAnalysisResponse,
  WatchlistItem
} from "@stock-research-copilot/shared";

const DEFAULT_API_ERROR = "服务暂时不可用，请稍后再试。";

export async function analyzeStock(
  request: StockAnalysisRequest
): Promise<StockAnalysisResponse> {
  return requestJson<StockAnalysisResponse>("/stocks/analyze", {
    body: JSON.stringify({
      query: request.query,
      market: request.market,
      report_type: request.report_type ?? "summary"
    }),
    headers: {
      "Content-Type": "application/json"
    },
    method: "POST"
  });
}

export async function listWatchlist(): Promise<WatchlistItem[]> {
  return requestJson<WatchlistItem[]>("/watchlist", {
    cache: "no-store"
  });
}

export async function getLatestDailyReport(): Promise<DailyReportResponse> {
  return requestJson<DailyReportResponse>("/daily-reports/latest", {
    cache: "no-store"
  });
}

export function getFriendlyApiErrorMessage(error: unknown): string {
  if (error instanceof MobileApiError) {
    if (error.code === "STOCK_NOT_FOUND") {
      return "没有找到对应股票，请检查名称或代码。";
    }

    if (error.code === "REPORT_NOT_FOUND" || error.code === "DAILY_REPORT_NOT_FOUND") {
      return "暂无可展示的报告。";
    }

    if (error.code === "WATCHLIST_EMPTY") {
      return "自选股为空，请先在 Web 或后端接口中添加自选股。";
    }

    if (error.code === "LLM_PROVIDER_ERROR") {
      return "AI 报告生成暂时失败，请稍后再试。";
    }

    return error.message || DEFAULT_API_ERROR;
  }

  return error instanceof Error ? error.message : DEFAULT_API_ERROR;
}

class MobileApiError extends Error {
  constructor(
    message: string,
    readonly code?: string,
    readonly status?: number,
    readonly details?: unknown
  ) {
    super(message);
    this.name = "MobileApiError";
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, init);
  const payload = (await response.json().catch(() => null)) as T | ApiErrorResponse | null;

  if (!response.ok) {
    const errorPayload = payload as ApiErrorResponse | null;
    throw new MobileApiError(
      errorPayload?.error?.message ?? DEFAULT_API_ERROR,
      errorPayload?.error?.code,
      response.status,
      errorPayload?.error?.details
    );
  }

  return payload as T;
}

export function getApiBaseUrl(): string {
  const configuredUrl = process.env.EXPO_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";
  return configuredUrl.replace(/\/api\/v1\/?$/, "/api").replace(/\/$/, "");
}
