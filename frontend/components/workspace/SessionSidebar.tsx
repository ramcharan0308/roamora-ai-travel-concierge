"use client";

import * as React from "react";
import Link from "next/link";
import {
  Compass,
  Home,
  Pencil,
  Plus,
  Search,
  Trash2,
  X,
} from "lucide-react";
import type { ChatSessionSummary } from "@/lib/chatApi";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

interface SessionSidebarProps {
  sessions: ChatSessionSummary[];
  activeSessionId: string;
  loading: boolean;
  isOpenDesktop: boolean;
  isOpenMobile: boolean;
  onCloseMobile: () => void;
  onCreateSession: () => void;
  onRenameSession: (sessionId: string, title: string) => Promise<void>;
  onDeleteSession: (sessionId: string) => Promise<void>;
}

export function SessionSidebar({
  sessions,
  activeSessionId,
  loading,
  isOpenDesktop,
  isOpenMobile,
  onCloseMobile,
  onCreateSession,
  onRenameSession,
  onDeleteSession,
}: SessionSidebarProps) {
  const [query, setQuery] = React.useState("");
  const [renameTarget, setRenameTarget] = React.useState<ChatSessionSummary | null>(null);
  const [renameTitle, setRenameTitle] = React.useState("");
  const [deleteTarget, setDeleteTarget] = React.useState<ChatSessionSummary | null>(null);
  const [busy, setBusy] = React.useState(false);

  const filtered = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return sessions;
    return sessions.filter(
      (s) =>
        s.title.toLowerCase().includes(q) ||
        s.selected_variant.toLowerCase().includes(q)
    );
  }, [sessions, query]);

  const handleRenameSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!renameTarget || !renameTitle.trim() || busy) return;
    setBusy(true);
    try {
      await onRenameSession(renameTarget.session_id, renameTitle.trim());
      setRenameTarget(null);
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTarget || busy) return;
    setBusy(true);
    try {
      await onDeleteSession(deleteTarget.session_id);
      setDeleteTarget(null);
    } finally {
      setBusy(false);
    }
  };

  const sidebarBody = (
    <div className="flex h-full flex-col bg-[#EFECE3]/85 text-[#172522]">
      <div className="flex items-center justify-between border-b border-[#122F29]/10 px-3.5 py-3">
        <Link href="/" className="rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43]">
          <RoamoraLogo variant="dark" />
        </Link>
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Close trips drawer"
          className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[#4E5F5A] hover:bg-[#122F29]/10 lg:hidden cursor-pointer"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      <div className="p-3 space-y-2.5">
        <Button
          type="button"
          onClick={() => {
            onCloseMobile();
            onCreateSession();
          }}
          className="h-10 w-full justify-start rounded-xl bg-[#122F29] px-3.5 text-sm font-semibold text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
        >
          <Plus className="mr-2 h-4 w-4" aria-hidden="true" />
          <span>New trip</span>
        </Button>

        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#4E5F5A]"
            aria-hidden="true"
          />
          <Input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter trips..."
            aria-label="Filter saved trips"
            className="h-9 rounded-xl bg-white pl-8 text-xs"
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-2 pb-3">
        <p className="px-2 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#4E5F5A]">
          Saved trips
        </p>

        {loading ? (
          <div className="space-y-2 px-1">
            <Skeleton className="h-12 w-full rounded-xl" />
            <Skeleton className="h-12 w-full rounded-xl" />
          </div>
        ) : filtered.length === 0 ? (
          <p className="px-2 py-4 text-xs text-[#4E5F5A]">
            {query ? "No matching saved trips." : "No saved trips yet."}
          </p>
        ) : (
          <ul className="space-y-1">
            {filtered.map((s) => {
              const isActive = s.session_id === activeSessionId;
              return (
                <li
                  key={s.session_id}
                  className={cn(
                    "group flex items-center justify-between gap-1 rounded-xl px-2.5 py-2 transition-colors",
                    isActive
                      ? "bg-[#122F29] text-[#F6F4EE]"
                      : "hover:bg-white/80 text-[#172522]"
                  )}
                >
                  <Link
                    href={`/chat/${encodeURIComponent(s.session_id)}`}
                    onClick={onCloseMobile}
                    className="flex min-w-0 flex-1 items-center gap-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C97652] rounded-md"
                  >
                    <Compass
                      className={cn(
                        "h-3.5 w-3.5 shrink-0",
                        isActive ? "text-[#DCE8DC]" : "text-[#164E43]"
                      )}
                      aria-hidden="true"
                    />
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold">{s.title}</p>
                      <p
                        className={cn(
                          "text-[10px] capitalize",
                          isActive ? "text-[#DCE8DC]/80" : "text-[#4E5F5A]"
                        )}
                      >
                        {s.selected_variant} ·{" "}
                        {new Date(s.updated_at).toLocaleDateString("en-IN", {
                          month: "short",
                          day: "numeric",
                        })}
                      </p>
                    </div>
                  </Link>

                  <div className="flex items-center gap-0.5 shrink-0 opacity-85 group-hover:opacity-100">
                    <button
                      type="button"
                      onClick={() => {
                        setRenameTarget(s);
                        setRenameTitle(s.title);
                      }}
                      aria-label={`Rename ${s.title}`}
                      className={cn(
                        "inline-flex h-7 w-7 items-center justify-center rounded-lg cursor-pointer",
                        isActive
                          ? "hover:bg-[#164E43] text-[#F6F4EE]"
                          : "hover:bg-[#EAE6DC] text-[#4E5F5A]"
                      )}
                    >
                      <Pencil className="h-3 w-3" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(s)}
                      aria-label={`Delete ${s.title}`}
                      className={cn(
                        "inline-flex h-7 w-7 items-center justify-center rounded-lg cursor-pointer",
                        isActive
                          ? "hover:bg-[#B91C1C] text-[#F6F4EE]"
                          : "hover:bg-[#FEF2F2] hover:text-[#B91C1C] text-[#4E5F5A]"
                      )}
                    >
                      <Trash2 className="h-3 w-3" aria-hidden="true" />
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <div className="border-t border-[#122F29]/10 p-3">
        <Link
          href="/"
          className="flex items-center gap-2 rounded-xl px-2.5 py-2 text-xs font-medium text-[#4E5F5A] hover:bg-white/80 hover:text-[#122F29]"
        >
          <Home className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Return to home</span>
        </Link>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop collapsible sidebar */}
      {isOpenDesktop && (
        <aside
          aria-label="Saved trips navigation"
          className="hidden lg:block w-[236px] shrink-0 border-r border-[#122F29]/12 h-full overflow-hidden"
        >
          {sidebarBody}
        </aside>
      )}

      {/* Mobile / Tablet drawer */}
      {isOpenMobile && (
        <div
          className="fixed inset-0 z-50 flex lg:hidden bg-[#122F29]/45 backdrop-blur-xs"
          onClick={(e) => {
            if (e.target === e.currentTarget) onCloseMobile();
          }}
        >
          <aside
            aria-label="Saved trips drawer"
            className="h-full w-72 max-w-[85vw] border-r border-[#122F29]/15 shadow-xl"
          >
            {sidebarBody}
          </aside>
        </div>
      )}

      <Dialog
        open={Boolean(renameTarget)}
        onOpenChange={(open) => !open && setRenameTarget(null)}
        title="Rename trip"
      >
        <form onSubmit={handleRenameSubmit} className="space-y-4">
          <Input
            value={renameTitle}
            onChange={(e) => setRenameTitle(e.target.value)}
            maxLength={200}
            aria-label="New trip title"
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
              disabled={busy || !renameTitle.trim()}
              className="rounded-full bg-[#122F29] text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
            >
              Save
            </Button>
          </div>
        </form>
      </Dialog>

      <Dialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="Delete saved trip?"
        description={`"${deleteTarget?.title ?? ""}" and its saved itinerary versions will be removed.`}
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
            disabled={busy}
            onClick={() => void handleDeleteConfirm()}
            className="rounded-full cursor-pointer"
          >
            Delete
          </Button>
        </div>
      </Dialog>
    </>
  );
}
