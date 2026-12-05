"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Compass, Loader2, Plus, Trash2 } from "lucide-react";
import {
  createSession,
  deleteSession,
  listSessions,
  type ChatSessionSummary,
} from "@/lib/chatApi";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/shared/StateViews";

export default function ChatIndexPage() {
  const router = useRouter();
  const [sessions, setSessions] = useState<ChatSessionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await listSessions();
      setSessions(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load saved trips.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    listSessions()
      .then((list) => {
        if (active) setSessions(list);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load saved trips.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleNewTrip = async () => {
    if (creating) return;
    setCreating(true);
    setError(null);
    try {
      const created = await createSession("New Roamora Trip");
      router.push(`/chat/${encodeURIComponent(created.session_id)}`);
    } catch (err) {
      setCreating(false);
      setError(err instanceof Error ? err.message : "Unable to create a new trip.");
    }
  };

  const handleDelete = async (sessionId: string) => {
    try {
      await deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.session_id !== sessionId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete session.");
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F4EE] text-[#172522]">
      <header className="border-b border-[#122F29]/10 bg-[#F6F4EE]/95">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
          <Link href="/" aria-label="Back to Roamora home">
            <RoamoraLogo variant="dark" />
          </Link>
          <Button
            type="button"
            onClick={() => void handleNewTrip()}
            disabled={creating}
            className="h-10 rounded-full bg-[#122F29] px-5 text-sm font-medium text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
          >
            {creating ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
            ) : (
              <Plus className="mr-2 h-4 w-4" aria-hidden="true" />
            )}
            <span>New trip</span>
          </Button>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-14">
        <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#C97652]">
              SAVED CONVERSATIONS
            </p>
            <h1 className="font-editorial mt-2 text-3xl font-semibold text-[#122F29] sm:text-4xl">
              My trips
            </h1>
          </div>
          <Link
            href="/"
            className="text-sm font-medium text-[#164E43] hover:underline"
          >
            Back to landing page
          </Link>
        </div>

        {error && (
          <div className="mb-6">
            <ErrorState message={error} onRetry={() => void load()} />
          </div>
        )}

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-20 w-full rounded-2xl" />
            <Skeleton className="h-20 w-full rounded-2xl" />
          </div>
        ) : sessions.length === 0 ? (
          <EmptyState
            title="No saved trips yet"
            description="Start a new trip conversation to get a personalized itinerary, transparent INR budget breakdown, and route plan."
            actionLabel="Start a new trip"
            onAction={() => void handleNewTrip()}
          />
        ) : (
          <ul className="space-y-3">
            {sessions.map((session) => (
              <li
                key={session.session_id}
                className="flex items-center justify-between gap-4 rounded-2xl border border-[#122F29]/12 bg-white px-5 py-4 transition-shadow hover:shadow-sm"
              >
                <Link
                  href={`/chat/${encodeURIComponent(session.session_id)}`}
                  className="flex min-w-0 flex-1 items-center gap-3.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] rounded-lg"
                >
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#DCE8DC] text-[#122F29]">
                    <Compass className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate font-editorial text-lg font-semibold text-[#122F29]">
                      {session.title}
                    </p>
                    <p className="mt-0.5 text-xs text-[#4E5F5A]">
                      Variant: <span className="capitalize">{session.selected_variant}</span> · Updated{" "}
                      {new Date(session.updated_at).toLocaleDateString("en-IN", {
                        month: "short",
                        day: "numeric",
                      })}
                    </p>
                  </div>
                </Link>

                <div className="flex items-center gap-2 shrink-0">
                  <Link
                    href={`/chat/${encodeURIComponent(session.session_id)}`}
                    className="inline-flex h-9 items-center gap-1 rounded-full border border-[#122F29]/15 px-3.5 text-xs font-semibold text-[#122F29] hover:bg-[#F6F4EE]"
                  >
                    <span>Open</span>
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                  <button
                    type="button"
                    onClick={() => void handleDelete(session.session_id)}
                    aria-label={`Delete ${session.title}`}
                    className="inline-flex h-9 w-9 items-center justify-center rounded-full text-[#4E5F5A] hover:bg-[#FEF2F2] hover:text-[#B91C1C] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
}
