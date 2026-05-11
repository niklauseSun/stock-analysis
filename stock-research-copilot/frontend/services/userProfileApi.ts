import type {
  ApiErrorResponse,
  UserProfile,
  UserProfileUpdateRequest
} from "@/types/stock";

const DEFAULT_ERROR_MESSAGE = "用户画像服务暂时不可用，请稍后再试。";

export async function getUserProfile(): Promise<UserProfile> {
  return requestJson<UserProfile>("/user/profile", {
    cache: "no-store"
  });
}

export async function updateUserProfile(
  request: UserProfileUpdateRequest
): Promise<UserProfile> {
  return requestJson<UserProfile>("/user/profile", {
    body: JSON.stringify(request),
    headers: {
      "Content-Type": "application/json"
    },
    method: "PUT"
  });
}

export function getFriendlyUserProfileErrorMessage(error: unknown) {
  if (error instanceof UserProfileApiError) {
    if (error.code === "VALIDATION_ERROR") {
      return "画像设置格式不正确，请检查选择项后重试。";
    }

    return error.message || DEFAULT_ERROR_MESSAGE;
  }

  return error instanceof Error ? error.message : DEFAULT_ERROR_MESSAGE;
}

class UserProfileApiError extends Error {
  constructor(
    message: string,
    readonly code?: string,
    readonly status?: number,
    readonly details?: unknown
  ) {
    super(message);
    this.name = "UserProfileApiError";
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, init);
  const payload = (await response.json().catch(() => null)) as T | ApiErrorResponse | null;

  if (!response.ok) {
    const errorPayload = payload as ApiErrorResponse | null;
    throw new UserProfileApiError(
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
