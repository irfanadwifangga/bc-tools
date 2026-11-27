import type { components } from "./schema";

export function extractApiErrorMessage(
  body: unknown,
  fallback: string,
  includeCode = true,
): string {
  if (body && typeof body === "object" && "error" in body) {
    const err = (body as components["schemas"]["ErrorResponse"]).error;
    if (err?.message && err.message.trim()) {
      return includeCode && err.code ? `${err.message} (${err.code})` : err.message;
    }
  }
  return fallback;
}

export function toErrorMessage(reason: unknown, fallback: string): string {
  return reason instanceof Error && !(reason instanceof TypeError) && reason.message
    ? reason.message
    : fallback;
}
