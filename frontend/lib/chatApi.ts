import type {
  ClarificationRequest,
  Itinerary,
  ItineraryVariantSummary,
  SSEEventType,
  StructuredPlanningFailure,
  TripMemory,
  TripVariant,
} from "@/types/roamora";

export interface ChatSessionSummary {
  session_id: string;
  title: string;
  status: string;
  selected_variant: TripVariant;
  selected_itinerary_id?: string | null;
  created_at: string;
  updated_at: string;
}

export interface PersistedMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sequence_no: number;
  turn_status: string;
  is_summarized: boolean;
  created_at: string;
}

export interface ItineraryVersionEntry {
  id: string;
  version: number;
  variant: TripVariant;
  total_estimated_inr: number;
  validation_status: string;
  created_at: string;
}

export interface ChatSessionDetail extends ChatSessionSummary {
  revision: number;
  memory: TripMemory;
  messages: PersistedMessage[];
  selected_itinerary: Itinerary | null;
  variants: Partial<Record<TripVariant, ItineraryVariantSummary>>;
  itinerary_versions: ItineraryVersionEntry[];
}

export interface EditSummary {
  previous_version?: number | null;
  updated_version?: number | null;
  previous_total_inr?: number | null;
  updated_total_inr?: number | null;
  cost_delta_inr?: number | null;
  affected_days?: number[];
  category_deltas_inr?: Record<string, number>;
  changed_items?: string[];
  preserved_decisions?: string[];
  new_warnings?: string[];
}

export interface SSEHandlers {
  onStatus?: (payload: { step: string; message: string }) => void;
  onClarification?: (payload: ClarificationRequest) => void;
  onToken?: (payload: { text?: string; delta?: string }) => void;
  onItinerary?: (payload: Itinerary) => void;
  onVariants?: (payload: { variants?: Partial<Record<TripVariant, ItineraryVariantSummary>> } & Record<string, unknown>) => void;
  onMemory?: (payload: TripMemory | { summarized?: boolean; summarized_count?: number; memory_version?: number }) => void;
  onError?: (payload: { code: string; message: string; failure?: StructuredPlanningFailure }) => void;
  onDone?: (payload: {
    message_id: string;
    itinerary_id?: string | null;
    itinerary_version?: number | null;
    revision?: number;
    edit_summary?: EditSummary | null;
  }) => void;
}

export class ApiHttpError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiHttpError";
    this.status = status;
  }
}

export function parseSSEBlock(
  frame: string
): { eventType: SSEEventType | string; payload: unknown } | null {
  const trimmed = frame.trim();
  if (!trimmed || trimmed.startsWith(":")) return null;

  let eventType: SSEEventType | string = "message";
  const dataLines: string[] = [];

  for (const rawLine of frame.split(/\r?\n/)) {
    if (rawLine.startsWith("event:")) {
      eventType = rawLine.slice(6).trim();
    } else if (rawLine.startsWith("data:")) {
      dataLines.push(rawLine.slice(5).trimStart());
    }
  }
  if (dataLines.length === 0) return null;

  const rawJson = dataLines.join("\n");
  return {
    eventType,
    payload: JSON.parse(rawJson),
  };
}

const TRANSIENT_WAKEUP_STATUSES = new Set([502, 503, 504]);

function sleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException("Aborted", "AbortError"));
      return;
    }
    const t = setTimeout(resolve, ms);
    signal?.addEventListener("abort", () => {
      clearTimeout(t);
      reject(new DOMException("Aborted", "AbortError"));
    }, { once: true });
  });
}

export async function createSession(title?: string): Promise<ChatSessionSummary> {
  for (let attempt = 0; attempt < 2; attempt++) {
    const res = await fetch("/api/chat/sessions", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(title ? { title } : {}),
    });
    if (res.ok) return res.json();
    if (attempt === 0 && TRANSIENT_WAKEUP_STATUSES.has(res.status)) {
      await sleep(2500);
      continue;
    }
    throw new ApiHttpError(`Failed to create session (${res.status})`, res.status);
  }
  throw new ApiHttpError("Failed to create session after retry", 503);
}

export async function listSessions(): Promise<ChatSessionSummary[]> {
  const res = await fetch("/api/chat/sessions", { credentials: "include" });
  if (!res.ok) throw new ApiHttpError(`Failed to list sessions (${res.status})`, res.status);
  return res.json();
}

export async function getSession(sessionId: string): Promise<ChatSessionDetail> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, {
    credentials: "include",
  });
  if (!res.ok) throw new ApiHttpError(`Failed to load session (${res.status})`, res.status);
  return res.json();
}

export async function renameSession(sessionId: string, title: string): Promise<void> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, {
    method: "PATCH",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  if (!res.ok) throw new ApiHttpError(`Failed to rename session (${res.status})`, res.status);
}

export async function deleteSession(sessionId: string): Promise<void> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!res.ok) throw new ApiHttpError(`Failed to delete session (${res.status})`, res.status);
}

export async function selectSessionVariant(
  sessionId: string,
  variant: TripVariant
): Promise<{ selected_variant: TripVariant; itinerary: Itinerary }> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}/variants/select`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ variant }),
  });
  if (!res.ok) throw new ApiHttpError(`Failed to select variant (${res.status})`, res.status);
  return res.json();
}

export interface StreamMessageOptions {
  llmMode?: string;
  travelDataMode?: string;
  signal?: AbortSignal;
}

export async function sendSessionMessageStream(
  sessionId: string,
  content: string,
  clientRequestId: string,
  handlers: SSEHandlers,
  signalOrOpts?: AbortSignal | StreamMessageOptions
): Promise<{ completed: boolean }> {
  const opts: StreamMessageOptions =
    signalOrOpts && "aborted" in signalOrOpts
      ? { signal: signalOrOpts }
      : (signalOrOpts ?? {});

  const body: Record<string, string> = {
    content,
    client_request_id: clientRequestId,
  };
  if (opts.llmMode) body.llm_mode = opts.llmMode;
  if (opts.travelDataMode) body.travel_data_mode = opts.travelDataMode;

  let res: Response | null = null;
  for (let attempt = 0; attempt < 2; attempt++) {
    const coldStartTimer = setTimeout(() => {
      handlers.onStatus?.({
        step: "wakeup",
        message: "Connecting to your travel concierge...",
      });
    }, 2500);

    try {
      res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}/messages`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify(body),
        signal: opts.signal,
      });
    } finally {
      clearTimeout(coldStartTimer);
    }

    if (res.ok && res.body) {
      break;
    }
    if (attempt === 0 && TRANSIENT_WAKEUP_STATUSES.has(res.status)) {
      handlers.onStatus?.({
        step: "wakeup",
        message: "Connecting to your travel concierge...",
      });
      await sleep(2500, opts.signal);
      continue;
    }
    throw new ApiHttpError(`SSE request failed (${res.status})`, res.status);
  }

  if (!res || !res.ok || !res.body) {
    throw new ApiHttpError(`SSE request failed (${res?.status ?? 503})`, res?.status ?? 503);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let sawDone = false;

  const dispatchFrame = (frame: string) => {
    const parsed = parseSSEBlock(frame);
    if (!parsed) return;
    const { eventType, payload } = parsed;

    switch (eventType) {
      case "status":
        handlers.onStatus?.(payload as { step: string; message: string });
        break;
      case "clarification":
        handlers.onClarification?.(payload as ClarificationRequest);
        break;
      case "token":
        handlers.onToken?.(payload as { text?: string; delta?: string });
        break;
      case "itinerary":
        handlers.onItinerary?.(payload as Itinerary);
        break;
      case "variants":
        handlers.onVariants?.(
          payload as { variants?: Partial<Record<TripVariant, ItineraryVariantSummary>> } & Record<string, unknown>
        );
        break;
      case "memory":
        handlers.onMemory?.(payload as TripMemory);
        break;
      case "error":
        handlers.onError?.(
          payload as { code: string; message: string; failure?: StructuredPlanningFailure }
        );
        break;
      case "done":
        sawDone = true;
        handlers.onDone?.(
          payload as {
            message_id: string;
            itinerary_id?: string | null;
            itinerary_version?: number | null;
            revision?: number;
            edit_summary?: EditSummary | null;
          }
        );
        break;
    }
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      buffer += decoder.decode();
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split(/\r?\n\r?\n/);
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      dispatchFrame(frame);
    }
  }

  if (buffer.trim()) {
    dispatchFrame(buffer);
  }

  return { completed: sawDone };
}
