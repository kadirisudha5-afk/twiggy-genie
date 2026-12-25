import axios, { AxiosError } from "axios";
import type { ApiErrorPayload } from "../types/api";

const TOKEN_STORAGE_KEY = "twiggy_genie_access_token";

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors in restricted environments
  }
}

const PRODUCTION_API_BASE_URL = "https://twiggy-genie-4wls.onrender.com";

export function resolveApiBaseUrl(
  isDev: boolean = import.meta.env.DEV,
  configuredUrl: string = import.meta.env.VITE_API_BASE_URL || ""
): string {
  if (isDev) {
    return "";
  }
  const configured = configuredUrl.trim();
  const raw = configured || PRODUCTION_API_BASE_URL;
  return raw.replace(/\/+$/, "").replace(/\/api$/i, "");
}

export const API_BASE_URL = resolveApiBaseUrl();

// In Vite dev, relative `/api/...` routes proxy cleanly to `http://127.0.0.1:8000`
// avoiding cross-origin preflight friction; deployed builds target VITE_API_BASE_URL or Render.
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 45000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export class ApiRequestError extends Error {
  status: number;
  errorCode: string;
  details: Record<string, unknown>;

  constructor(message: string, status = 500, errorCode = "api_error", details: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.errorCode = errorCode;
    this.details = details;
  }
}

export function parseApiError(err: unknown): ApiRequestError {
  if (err instanceof ApiRequestError) {
    return err;
  }
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<ApiErrorPayload | { detail?: unknown }>;
    const status = axiosErr.response?.status ?? 0;
    const data = axiosErr.response?.data;
    if (data && typeof data === "object") {
      if ("detail" in data && typeof data.detail === "string") {
        const errorCode = "error" in data && typeof data.error === "string" ? data.error : "api_error";
        const details = "details" in data && typeof data.details === "object" && data.details ? (data.details as Record<string, unknown>) : {};
        return new ApiRequestError(data.detail, status, errorCode, details);
      }
      if ("detail" in data && Array.isArray(data.detail) && data.detail.length > 0) {
        const first = data.detail[0] as { msg?: string; loc?: Array<string | number> };
        const field = first?.loc?.length ? String(first.loc[first.loc.length - 1]) : "";
        const msg = first?.msg || "Validation error";
        return new ApiRequestError(
          field && field !== "body" ? `${field}: ${msg}` : msg,
          status,
          "validation_error"
        );
      }
    }
    if (status === 0) {
      const targetHint = import.meta.env.DEV
        ? "Ensure the API server is running on port 8000."
        : `Could not connect to ${API_BASE_URL}. Please check network connectivity or backend CORS settings.`;
      return new ApiRequestError(
        `Unable to reach Twiggy Genie backend. ${targetHint}`,
        0,
        "network_error"
      );
    }
    if (status >= 500) {
      const serverHint = import.meta.env.DEV
        ? "Ensure the backend server on port 8000 is running and healthy."
        : "The backend server returned an error. Please try again shortly.";
      return new ApiRequestError(
        `Server error (HTTP ${status}). ${serverHint}`,
        status,
        "server_error"
      );
    }
    return new ApiRequestError(axiosErr.message || "Request failed", status);
  }
  if (err instanceof Error) {
    return new ApiRequestError(err.message);
  }
  return new ApiRequestError("An unexpected error occurred.");
}
