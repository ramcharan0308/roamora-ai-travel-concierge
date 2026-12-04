import type {
  ClarificationRequest,
  Itinerary,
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

export interface ChatSessionDetail extends ChatSessionSummary {
  revision: number;
  memory: TripMemory;
  messages: PersistedMessage[];
  selected_itinerary: Itinerary | null;
  variants: Record<string, unknown>;
  itinerary_versions: Array<{
    id: string;
    version: number;
    variant: TripVariant;
    total_estimated_inr: number;
    validation_status: string;
    created_at: string;
  }>;
}

export interface SSEHandlers {
  onStatus?: (payload: { step: string; message: string }) => void;
  onClarification?: (payload: ClarificationRequest) => void;
  onToken?: (payload: { text: string }) => void;
  onItinerary?: (payload: Itinerary) => void;
  onVariants?: (payload: Record<string, unknown>) => void;
  onMemory?: (payload: Record<string, unknown>) => void;
  onError?: (payload: { code: string; message: string; failure?: StructuredPlanningFailure }) => void;
  onDone?: (payload: { message_id: string; itinerary_id?: string | null; revision?: number }) => void;
}

export async function createSession(title?: string): Promise<ChatSessionSummary> {
  const res = await fetch("/api/chat/sessions", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(title ? { title } : {}),
  });
  if (!res.ok) throw new Error(`Failed to create session (${res.status})`);
  return res.json();
}

export async function listSessions(): Promise<ChatSessionSummary[]> {
  const res = await fetch("/api/chat/sessions", { credentials: "include" });
  if (!res.ok) throw new Error(`Failed to list sessions (${res.status})`);
  return res.json();
}

export async function getSession(sessionId: string): Promise<ChatSessionDetail> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(`Failed to load session (${res.status})`);
  return res.json();
}

export async function renameSession(sessionId: string, title: string): Promise<void> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, {
    method: "PATCH",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  if (!res.ok) throw new Error(`Failed to rename session (${res.status})`);
}

export async function deleteSession(sessionId: string): Promise<void> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!res.ok) throw new Error(`Failed to delete session (${res.status})`);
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
  if (!res.ok) throw new Error(`Failed to select variant (${res.status})`);
  return res.json();
}

export async function sendSessionMessageStream(
  sessionId: string,
  content: string,
  clientRequestId: string,
  handlers: SSEHandlers,
  signal?: AbortSignal
): Promise<void> {
  const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}/messages`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify({ content, client_request_id: clientRequestId }),
    signal,
  });

  if (!res.ok || !res.body) {
    throw new Error(`SSE request failed (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      if (!frame.trim() || frame.startsWith(":")) continue;
      let eventType: SSEEventType | string = "message";
      const dataLines: string[] = [];

      for (const line of frame.split("\n")) {
        if (line.startsWith("event:")) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }
      if (dataLines.length === 0) continue;
      const payload = JSON.parse(dataLines.join("\n"));

      switch (eventType) {
        case "status":
          handlers.onStatus?.(payload);
          break;
        case "clarification":
          handlers.onClarification?.(payload);
          break;
        case "token":
          handlers.onToken?.(payload);
          break;
        case "itinerary":
          handlers.onItinerary?.(payload);
          break;
        case "variants":
          handlers.onVariants?.(payload);
          break;
        case "memory":
          handlers.onMemory?.(payload);
          break;
        case "error":
          handlers.onError?.(payload);
          break;
        case "done":
          handlers.onDone?.(payload);
          break;
      }
    }
  }
}
