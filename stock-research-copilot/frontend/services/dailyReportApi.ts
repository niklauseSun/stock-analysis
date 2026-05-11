import type { ApiErrorResponse, DailyReportResponse } from "@/types/stock";

const DEFAULT_ERROR_MESSAGE = "自选股日报服务暂时不可用，请稍后再试。";

export async function generateDailyReport(): Promise<DailyReportResponse> {
  return requestJson<DailyReportResponse>("/daily-reports/generate", {
    method: "POST"
  });
}

export async function getLatestDailyReport(): Promise<DailyReportResponse> {
  return requestJson<DailyReportResponse>("/daily-reports/latest", {
    cache: "no-store"
  });
}

export async function getDailyReportByDate(reportDate: string): Promise<DailyReportResponse> {
  return requestJson<DailyReportResponse>(
    `/daily-reports?date=${encodeURIComponent(reportDate)}`,
    {
      cache: "no-store"
    }
  );
}

export function getFriendlyDailyReportErrorMessage(error: unknown) {
  if (error instanceof DailyReportApiError) {
    if (error.code === "WATCHLIST_EMPTY") {
      return "自选股为空，请先添加自选股后再生成日报。";
    }

    if (error.code === "DAILY_REPORT_NOT_FOUND") {
      return "暂无对应日期的自选股日报。";
    }

    if (error.code === "LLM_PROVIDER_ERROR") {
      return "AI 日报生成暂时失败，请稍后再试。";
    }

    return error.message || DEFAULT_ERROR_MESSAGE;
  }

  return error instanceof Error ? error.message : DEFAULT_ERROR_MESSAGE;
}

export function isWatchlistEmptyError(error: unknown) {
  return error instanceof DailyReportApiError && error.code === "WATCHLIST_EMPTY";
}

export function isDailyReportNotFoundError(error: unknown) {
  return error instanceof DailyReportApiError && error.code === "DAILY_REPORT_NOT_FOUND";
}

class DailyReportApiError extends Error {
  constructor(
    message: string,
    readonly code?: string,
    readonly status?: number,
    readonly details?: unknown
  ) {
    super(message);
    this.name = "DailyReportApiError";
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, init);
  const payload = (await response.json().catch(() => null)) as T | ApiErrorResponse | null;

  if (!response.ok) {
    const errorPayload = payload as ApiErrorResponse | null;
    throw new DailyReportApiError(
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
