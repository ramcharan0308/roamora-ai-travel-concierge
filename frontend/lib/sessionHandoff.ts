"use client";

export interface PendingPromptPayload {
  content: string;
  clientRequestId: string;
  createdAt: number;
}

const STORAGE_PREFIX = "roamora:pending_prompt:";
const MAX_AGE_MS = 5 * 60 * 1000;

export function generateClientRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `req-${crypto.randomUUID()}`;
  }
  return `req-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function savePendingPrompt(
  sessionId: string,
  content: string,
  clientRequestId: string = generateClientRequestId()
): string {
  if (typeof window === "undefined") return clientRequestId;
  try {
    const payload: PendingPromptPayload = {
      content,
      clientRequestId,
      createdAt: Date.now(),
    };
    window.sessionStorage.setItem(`${STORAGE_PREFIX}${sessionId}`, JSON.stringify(payload));
  } catch {
    // Ignore storage quota errors cleanly
  }
  return clientRequestId;
}

export function consumePendingPrompt(sessionId: string): PendingPromptPayload | null {
  if (typeof window === "undefined") return null;
  const key = `${STORAGE_PREFIX}${sessionId}`;
  try {
    const raw = window.sessionStorage.getItem(key);
    if (!raw) return null;
    window.sessionStorage.removeItem(key);
    const parsed = JSON.parse(raw) as PendingPromptPayload;
    if (!parsed?.content || Date.now() - (parsed.createdAt ?? 0) > MAX_AGE_MS) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}
