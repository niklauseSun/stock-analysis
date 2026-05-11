import type {
  ApiErrorResponse,
  IndustryComparisonResponse,
  StockAnalysisRequest,
  StockAnalysisResponse
} from "@/types/stock";

const DEFAULT_ERROR_MESSAGE = "分析服务暂时不可用，请稍后再试。";
const REPORT_CACHE_PREFIX = "stock-research-report:";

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

export async function getStockReport(reportId: string): Promise<StockAnalysisResponse> {
  try {
    return await requestJson<StockAnalysisResponse>(
      `/reports/${encodeURIComponent(reportId)}`,
      {
        cache: "no-store"
      }
    );
  } catch (error) {
    if (
      error instanceof StockApiError &&
      (error.code === "REPORT_NOT_FOUND" || error.code === "VALIDATION_ERROR")
    ) {
      throw new StockApiError("报告不存在或已过期", "REPORT_NOT_FOUND", error.status);
    }

    throw error;
  }
}

export async function getIndustryComparison(
  symbol: string
): Promise<IndustryComparisonResponse> {
  return requestJson<IndustryComparisonResponse>(
    `/stocks/${encodeURIComponent(symbol)}/industry-comparison`,
    {
      cache: "no-store"
    }
  );
}

export function cacheStockReport(report: StockAnalysisResponse) {
  if (typeof window === "undefined") {
    return;
  }

  try {
    window.sessionStorage.setItem(
      `${REPORT_CACHE_PREFIX}${report.report_id}`,
      JSON.stringify(report)
    );
  } catch {
    // Detail pages can still load from GET /api/reports/{report_id}.
  }
}

export function readCachedStockReport(reportId: string): StockAnalysisResponse | null {
  if (typeof window === "undefined") {
    return null;
  }

  try {
    const cached = window.sessionStorage.getItem(`${REPORT_CACHE_PREFIX}${reportId}`);
    if (!cached) {
      return null;
    }

    return JSON.parse(cached) as StockAnalysisResponse;
  } catch {
    try {
      window.sessionStorage.removeItem(`${REPORT_CACHE_PREFIX}${reportId}`);
    } catch {
      // Ignore storage cleanup failures in restricted browser contexts.
    }
    return null;
  }
}

export function getFriendlyApiErrorMessage(error: unknown) {
  if (error instanceof StockApiError) {
    if (error.code === "STOCK_NOT_FOUND") {
      return "没有找到对应股票，请检查名称或代码。";
    }

    if (error.code === "STOCK_MARKET_MISMATCH") {
      return "股票市场与输入条件不匹配，请调整后重试。";
    }

    if (error.code === "LLM_PROVIDER_ERROR") {
      return "AI 报告生成暂时失败，行情、新闻和公告数据未丢失。";
    }

    if (error.code === "REPORT_NOT_FOUND") {
      return "报告不存在或已过期";
    }

    return error.message || DEFAULT_ERROR_MESSAGE;
  }

  return error instanceof Error ? error.message : DEFAULT_ERROR_MESSAGE;
}

class StockApiError extends Error {
  constructor(
    message: string,
    readonly code?: string,
    readonly status?: number,
    readonly details?: unknown
  ) {
    super(message);
    this.name = "StockApiError";
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, init);
  const payload = (await response.json().catch(() => null)) as T | ApiErrorResponse | null;

  if (!response.ok) {
    const errorPayload = payload as ApiErrorResponse | null;
    throw new StockApiError(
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
