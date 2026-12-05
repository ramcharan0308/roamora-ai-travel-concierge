"use client";

import Link from "next/link";
import {
  Copy,
  History,
  MessageSquare,
  PanelLeft,
  Compass,
  Home,
  Printer,
  SlidersHorizontal,
} from "lucide-react";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";
import type { TripVariant } from "@/types/roamora";
import { cn } from "@/lib/utils";

interface WorkspaceHeaderProps {
  sessionId: string;
  title: string;
  selectedVariant: TripVariant;
  versionCount: number;
  hasItinerary: boolean;
  sidebarOpen: boolean;
  onToggleSidebar: () => void;
  mobilePane: "chat" | "dashboard";
  onChangeMobilePane: (pane: "chat" | "dashboard") => void;
  onOpenHistory: () => void;
  onOpenPreferences: () => void;
  onCopySummary: () => void;
}

export function WorkspaceHeader({
  sessionId,
  title,
  selectedVariant,
  versionCount,
  hasItinerary,
  sidebarOpen,
  onToggleSidebar,
  mobilePane,
  onChangeMobilePane,
  onOpenHistory,
  onOpenPreferences,
  onCopySummary,
}: WorkspaceHeaderProps) {
  return (
    <header className="sticky top-0 z-30 flex h-14 shrink-0 items-center justify-between gap-3 border-b border-[#122F29]/12 bg-[#F6F4EE]/95 px-3 backdrop-blur-md sm:px-4">
      <div className="flex items-center gap-2.5 min-w-0">
        <button
          type="button"
          onClick={onToggleSidebar}
          aria-label={sidebarOpen ? "Collapse trips sidebar" : "Open trips sidebar"}
          aria-expanded={sidebarOpen}
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#122F29]/12 bg-white text-[#122F29] transition-colors hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
        >
          <PanelLeft className="h-4 w-4" aria-hidden="true" />
        </button>

        <Link
          href="/"
          aria-label="Roamora home"
          className="hidden sm:inline-flex shrink-0 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43]"
        >
          <RoamoraLogo variant="dark" showWordmark={false} />
        </Link>

        <div className="min-w-0">
          <h1 className="truncate font-editorial text-base font-semibold text-[#122F29] sm:text-lg">
            {title}
          </h1>
        </div>

        <span className="hidden md:inline-flex items-center rounded-full bg-[#DCE8DC] px-2.5 py-0.5 text-[11px] font-semibold capitalize text-[#122F29] shrink-0">
          {selectedVariant}
        </span>
      </div>

      {/* Mobile / Tablet segmented Chat | Trip Plan switch */}
      <div
        role="tablist"
        aria-label="Workspace view switch"
        className="inline-flex rounded-full border border-[#122F29]/15 bg-white p-0.5 lg:hidden"
      >
        <button
          type="button"
          role="tab"
          aria-selected={mobilePane === "chat"}
          onClick={() => onChangeMobilePane("chat")}
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition-colors cursor-pointer",
            mobilePane === "chat"
              ? "bg-[#122F29] text-[#F6F4EE]"
              : "text-[#4E5F5A] hover:text-[#122F29]"
          )}
        >
          <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Chat</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mobilePane === "dashboard"}
          onClick={() => onChangeMobilePane("dashboard")}
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition-colors cursor-pointer",
            mobilePane === "dashboard"
              ? "bg-[#122F29] text-[#F6F4EE]"
              : "text-[#4E5F5A] hover:text-[#122F29]"
          )}
        >
          <Compass className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Trip plan</span>
        </button>
      </div>

      <div className="hidden lg:flex items-center gap-2 shrink-0">
        <button
          type="button"
          onClick={onOpenPreferences}
          className="inline-flex h-8 items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-white px-3 text-xs font-medium text-[#122F29] hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
        >
          <SlidersHorizontal className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
          <span>Preferences</span>
        </button>

        {hasItinerary && (
          <>
            <button
              type="button"
              onClick={onCopySummary}
              className="inline-flex h-8 items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-white px-3 text-xs font-medium text-[#122F29] hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
            >
              <Copy className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
              <span>Copy summary</span>
            </button>
            <Link
              href={`/chat/${encodeURIComponent(sessionId)}/print`}
              className="inline-flex h-8 items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-white px-3 text-xs font-medium text-[#122F29] hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43]"
            >
              <Printer className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
              <span>Print / Save as PDF</span>
            </Link>
          </>
        )}

        {versionCount > 0 && (
          <button
            type="button"
            onClick={onOpenHistory}
            className="inline-flex h-8 items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-white px-3 text-xs font-medium text-[#122F29] hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
          >
            <History className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
            <span>History ({versionCount})</span>
          </button>
        )}
        <Link
          href="/"
          className="inline-flex h-8 items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-white px-3 text-xs font-medium text-[#122F29] hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43]"
        >
          <Home className="h-3.5 w-3.5 text-[#4E5F5A]" aria-hidden="true" />
          <span>Home</span>
        </Link>
      </div>
    </header>
  );
}
