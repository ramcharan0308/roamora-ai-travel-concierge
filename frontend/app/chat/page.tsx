"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  Compass,
  Loader2,
  Pencil,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  createSession,
  deleteSession,
  listSessions,
  renameSession,
  type ChatSessionSummary,
} from "@/lib/chatApi";
import { savePendingPrompt } from "@/lib/sessionHandoff";
import { STARTER_PROMPTS } from "@/components/landing/TravelPromptComposer";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorState } from "@/components/shared/StateViews";
import { useToast } from "@/components/ui/toast";

export default function ChatIndexPage() {
  const router = useRouter();
  const { pushToast } = useToast();

  const [sessions, setSessions] = useState<ChatSessionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [prompt, setPrompt] = useState("");
  const [submittingPrompt, setSubmittingPrompt] = useState(false);
  const [promptError, setPromptError] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [renameTarget, setRenameTarget] = useState<ChatSessionSummary | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<ChatSessionSummary | null>(null);
  const [busyAction, setBusyAction] = useState(false);

  const fetchSessions = async () => {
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

  const filteredSessions = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return sessions;
    return sessions.filter(
      (s) =>
        s.title.toLowerCase().includes(q) ||
        s.selected_variant.toLowerCase().includes(q)
    );
  }, [sessions, searchQuery]);

  const handleStartFromPrompt = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = prompt.trim();
    if (!trimmed) {
      setPromptError("Describe your destination, duration, or target budget to start.");
      return;
    }
    if (submittingPrompt) return;
    setSubmittingPrompt(true);
    setPromptError(null);
    try {
      const title = trimmed.length > 44 ? `${trimmed.slice(0, 44).trimEnd()}…` : trimmed;
      const created = await createSession(title);
      savePendingPrompt(created.session_id, trimmed);
      router.push(`/chat/${encodeURIComponent(created.session_id)}`);
    } catch (err) {
      setSubmittingPrompt(false);
      setPromptError(err instanceof Error ? err.message : "Unable to start a new trip.");
    }
  };

  const handleBlankTrip = async () => {
    if (submittingPrompt) return;
    setSubmittingPrompt(true);
    try {
      const created = await createSession("New Trip");
      router.push(`/chat/${encodeURIComponent(created.session_id)}`);
    } catch (err) {
      setSubmittingPrompt(false);
      pushToast({
        title: "Could not create trip",
        description: err instanceof Error ? err.message : "Please try again.",
        variant: "error",
      });
    }
  };

  const confirmRename = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!renameTarget || !renameValue.trim() || busyAction) return;
    setBusyAction(true);
    try {
      const nextTitle = renameValue.trim();
      await renameSession(renameTarget.session_id, nextTitle);
      setSessions((prev) =>
        prev.map((s) =>
          s.session_id === renameTarget.session_id ? { ...s, title: nextTitle } : s
        )
      );
      setRenameTarget(null);
      pushToast({ title: "Trip renamed", variant: "success" });
    } catch (err) {
      pushToast({
        title: "Rename failed",
        description: err instanceof Error ? err.message : "Please try again.",
        variant: "error",
      });
    } finally {
      setBusyAction(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget || busyAction) return;
    setBusyAction(true);
    try {
      await deleteSession(deleteTarget.session_id);
      setSessions((prev) => prev.filter((s) => s.session_id !== deleteTarget.session_id));
      setDeleteTarget(null);
      pushToast({ title: "Trip deleted", variant: "success" });
    } catch (err) {
      pushToast({
        title: "Delete failed",
        description: err instanceof Error ? err.message : "Please try again.",
        variant: "error",
      });
    } finally {
      setBusyAction(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F4EE] text-[#172522]">
      <header className="sticky top-0 z-30 border-b border-[#122F29]/10 bg-[#F6F4EE]/95 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link href="/" aria-label="Back to Roamora home">
            <RoamoraLogo variant="dark" />
          </Link>
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="hidden text-sm font-medium text-[#4E5F5A] hover:text-[#122F29] sm:inline"
            >
              Landing page
            </Link>
            <Button
              type="button"
              onClick={() => void handleBlankTrip()}
              disabled={submittingPrompt}
              className="h-10 rounded-full bg-[#122F29] px-5 text-sm font-medium text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
            >
              <Plus className="mr-1.5 h-4 w-4" aria-hidden="true" />
              <span>Blank trip</span>
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-12">
        {/* New Trip Composer Card */}
        <section
          aria-labelledby="new-trip-heading"
          className="rounded-3xl border border-[#122F29]/12 bg-white p-6 shadow-xs sm:p-8"
        >
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#C97652]">
            CONCIERGE WORKSPACE
          </p>
          <h1
            id="new-trip-heading"
            className="font-editorial mt-2 text-3xl font-semibold text-[#122F29] sm:text-4xl"
          >
            Where would you like to explore next?
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-[#4E5F5A] sm:text-base">
            Start a new trip conversation or reopen one of your saved itineraries below.
          </p>

          <form onSubmit={handleStartFromPrompt} className="mt-6 space-y-3">
            <label htmlFor="hub-trip-prompt" className="sr-only">
              Describe your new trip
            </label>
            <div className="rounded-2xl border border-[#122F29]/15 bg-[#F6F4EE]/60 p-3 focus-within:border-[#164E43] focus-within:ring-2 focus-within:ring-[#164E43]/20">
              <textarea
                id="hub-trip-prompt"
                rows={2}
                value={prompt}
                onChange={(e) => {
                  setPrompt(e.target.value);
                  if (promptError) setPromptError(null);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    void handleStartFromPrompt(e);
                  }
                }}
                disabled={submittingPrompt}
                placeholder="Plan a 5-day family trip to Kerala under ₹50,000..."
                className="w-full resize-none bg-transparent px-2 py-1 text-base text-[#172522] placeholder:text-[#4E5F5A]/75 focus:outline-none"
              />
              <div className="mt-2 flex flex-col gap-2 border-t border-[#122F29]/10 pt-2.5 sm:flex-row sm:items-center sm:justify-between">
                <span className="inline-flex items-center gap-1.5 text-xs text-[#4E5F5A]">
                  <Sparkles className="h-3.5 w-3.5 text-[#C97652]" aria-hidden="true" />
                  <span>Press Enter to start planning</span>
                </span>
                <Button
                  type="submit"
                  disabled={submittingPrompt}
                  className="h-10 rounded-full bg-[#122F29] px-5 text-sm font-semibold text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
                >
                  {submittingPrompt ? (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
                  ) : (
                    <ArrowRight className="mr-2 h-4 w-4" aria-hidden="true" />
                  )}
                  <span>Start planning</span>
                </Button>
              </div>
            </div>

            {promptError && <ErrorState title="Check your prompt" message={promptError} />}

            <div className="flex flex-wrap gap-2 pt-1">
              {STARTER_PROMPTS.map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => {
                    setPrompt(chip);
                    setPromptError(null);
                  }}
                  className="rounded-full border border-[#122F29]/15 bg-[#F6F4EE] px-3.5 py-1.5 text-xs font-medium text-[#122F29] transition-colors hover:bg-[#DCE8DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
                >
                  {chip}
                </button>
              ))}
            </div>
          </form>
        </section>

        {/* Saved Trips List */}
        <section aria-labelledby="saved-trips-heading" className="mt-10">
          <div className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <h2
                id="saved-trips-heading"
                className="font-editorial text-2xl font-semibold text-[#122F29]"
              >
                Saved trips
              </h2>
              <p className="text-xs text-[#4E5F5A]">
                Stored privately in your anonymous browser session.
              </p>
            </div>
            <div className="relative w-full sm:w-72">
              <Search
                className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#4E5F5A]"
                aria-hidden="true"
              />
              <Input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search saved trips..."
                aria-label="Search saved trips"
                className="h-10 rounded-full pl-10"
              />
            </div>
          </div>

          {error && (
            <div className="mb-6">
              <ErrorState message={error} onRetry={() => void fetchSessions()} />
            </div>
          )}

          {loading ? (
            <div className="space-y-3">
              <Skeleton className="h-20 w-full rounded-2xl" />
              <Skeleton className="h-20 w-full rounded-2xl" />
            </div>
          ) : filteredSessions.length === 0 ? (
            <EmptyState
              title={searchQuery ? "No matching trips" : "No saved trips yet"}
              description={
                searchQuery
                  ? "Try clearing your search filter or start a brand-new trip above."
                  : "Use the prompt composer above to generate your first personalized itinerary."
              }
              actionLabel={searchQuery ? "Clear search" : "Create blank trip"}
              onAction={() => {
                if (searchQuery) setSearchQuery("");
                else void handleBlankTrip();
              }}
            />
          ) : (
            <ul className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {filteredSessions.map((session) => (
                <li
                  key={session.session_id}
                  className="flex items-center justify-between gap-3 rounded-2xl border border-[#122F29]/12 bg-white px-5 py-4 transition-shadow hover:shadow-sm"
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
                        <span className="capitalize">{session.selected_variant}</span> · Updated{" "}
                        {new Date(session.updated_at).toLocaleDateString("en-IN", {
                          month: "short",
                          day: "numeric",
                        })}
                      </p>
                    </div>
                  </Link>

                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      type="button"
                      onClick={() => {
                        setRenameTarget(session);
                        setRenameValue(session.title);
                      }}
                      aria-label={`Rename ${session.title}`}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-full text-[#4E5F5A] hover:bg-[#F6F4EE] hover:text-[#122F29] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
                    >
                      <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(session)}
                      aria-label={`Delete ${session.title}`}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-full text-[#4E5F5A] hover:bg-[#FEF2F2] hover:text-[#B91C1C] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>

      <Dialog
        open={Boolean(renameTarget)}
        onOpenChange={(open) => !open && setRenameTarget(null)}
        title="Rename trip"
        description="Give this conversation a clear title so it is easy to find later."
      >
        <form onSubmit={confirmRename} className="space-y-4">
          <Input
            value={renameValue}
            onChange={(e) => setRenameValue(e.target.value)}
            maxLength={200}
            aria-label="Trip title"
            autoFocus
          />
          <div className="flex justify-end gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => setRenameTarget(null)}
              className="rounded-full cursor-pointer"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={busyAction || !renameValue.trim()}
              className="rounded-full bg-[#122F29] text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
            >
              Save title
            </Button>
          </div>
        </form>
      </Dialog>

      <Dialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="Delete saved trip?"
        description={`"${deleteTarget?.title ?? ""}" and its itinerary history will be permanently removed.`}
      >
        <div className="flex justify-end gap-2">
          <Button
            type="button"
            variant="outline"
            onClick={() => setDeleteTarget(null)}
            className="rounded-full cursor-pointer"
          >
            Cancel
          </Button>
          <Button
            type="button"
            variant="destructive"
            disabled={busyAction}
            onClick={() => void confirmDelete()}
            className="rounded-full cursor-pointer"
          >
            Delete trip
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
