import type {
  ApiErrorResponse,
  WatchlistCreateRequest,
  WatchlistItem
} from "@/types/stock";

const DEFAULT_ERROR_MESSAGE = "自选股服务暂时不可用，请稍后再试。";

export async function listWatchlist(): Promise<WatchlistItem[]> {
  return requestJson<WatchlistItem[]>("/watchlist", {
    cache: "no-store"
  });
}

export async function addWatchlistItem(
  request: WatchlistCreateRequest
): Promise<WatchlistItem> {
  return requestJson<WatchlistItem>("/watchlist", {
    body: JSON.stringify({
      symbol: request.symbol,
      group_name: request.group_name ?? "默认",
      note: request.note || undefined
    }),
    headers: {
      "Content-Type": "application/json"
    },
    method: "POST"
  });
}

export async function deleteWatchlistItem(symbol: string): Promise<void> {
  await requestJson<void>(`/watchlist/${encodeURIComponent(symbol)}`, {
    method: "DELETE"
  });
}

export function getFriendlyWatchlistErrorMessage(error: unknown) {
  if (error instanceof WatchlistApiError) {
    if (error.code === "WATCHLIST_ITEM_EXISTS") {
      return "这只股票已在自选股中。";
    }

    if (error.code === "WATCHLIST_ITEM_NOT_FOUND") {
      return "自选股记录不存在或已删除。";
    }

    if (error.code === "STOCK_NOT_FOUND") {
      return "没有找到对应股票，请检查名称或代码。";
    }

    return error.message || DEFAULT_ERROR_MESSAGE;
  }

  return error instanceof Error ? error.message : DEFAULT_ERROR_MESSAGE;
}

class WatchlistApiError extends Error {
  constructor(
    message: string,
    readonly code?: string,
    readonly status?: number,
    readonly details?: unknown
  ) {
    super(message);
    this.name = "WatchlistApiError";
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, init);

  if (response.status === 204) {
    return undefined as T;
  }

  const payload = (await response.json().catch(() => null)) as T | ApiErrorResponse | null;
  if (!response.ok) {
    const errorPayload = payload as ApiErrorResponse | null;
    throw new WatchlistApiError(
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
