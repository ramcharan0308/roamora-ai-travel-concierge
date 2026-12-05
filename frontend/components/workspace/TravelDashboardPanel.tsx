"use client";

import * as React from "react";
import {
  BedDouble,
  CalendarDays,
  Car,
  Compass,
  Layers,
  Map as MapIcon,
  Wallet,
} from "lucide-react";
import type {
  Itinerary,
  ItineraryVariantSummary,
  TripMemory,
  TripVariant,
} from "@/types/roamora";
import { OverviewTab } from "@/components/workspace/OverviewTab";
import { ItineraryTab } from "@/components/workspace/ItineraryTab";
import { StaysTab } from "@/components/workspace/StaysTab";
import { TransportTab } from "@/components/workspace/TransportTab";
import { BudgetTab } from "@/components/workspace/BudgetTab";
import { VariantsTab } from "@/components/workspace/VariantsTab";
import { MapTab } from "@/components/workspace/MapTab";
import { cn } from "@/lib/utils";

export type DashboardTabId =
  | "overview"
  | "itinerary"
  | "stays"
  | "transport"
  | "budget"
  | "variants"
  | "map";

const TABS: Array<{ id: DashboardTabId; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: "overview", label: "Overview", icon: Compass },
  { id: "itinerary", label: "Itinerary", icon: CalendarDays },
  { id: "stays", label: "Stays", icon: BedDouble },
  { id: "transport", label: "Transport", icon: Car },
  { id: "budget", label: "Budget", icon: Wallet },
  { id: "variants", label: "Variants", icon: Layers },
  { id: "map", label: "Map", icon: MapIcon },
];

interface TravelDashboardPanelProps {
  activeTab: DashboardTabId;
  onChangeTab: (tab: DashboardTabId) => void;
  selectedDay: number;
  onSelectDay: (day: number) => void;
  itinerary: Itinerary | null;
  memory: TripMemory | null;
  variants: Partial<Record<TripVariant, ItineraryVariantSummary>>;
  selectedVariant: TripVariant;
  selectingVariant: TripVariant | null;
  streaming: boolean;
  onSelectVariant: (variant: TripVariant) => void;
  onAskAction: (prompt: string) => void;
}

export function TravelDashboardPanel({
  activeTab,
  onChangeTab,
  selectedDay,
  onSelectDay,
  itinerary,
  memory,
  variants,
  selectedVariant,
  selectingVariant,
  streaming,
  onSelectVariant,
  onAskAction,
}: TravelDashboardPanelProps) {
  return (
    <section
      aria-label="Travel dashboard"
      className="flex h-full min-h-0 flex-col bg-[#F6F4EE]"
    >
      {/* Segmented Navigation Bar */}
      <div className="shrink-0 border-b border-[#122F29]/12 bg-[#F6F4EE]/95 px-4 py-2.5">
        <div
          role="tablist"
          aria-label="Travel dashboard sections"
          className="flex items-center gap-1.5 overflow-x-auto pb-0.5"
        >
          {TABS.map((tab) => {
            const Icon = tab.icon;
            const isSelected = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={isSelected}
                onClick={() => onChangeTab(tab.id)}
                className={cn(
                  "inline-flex shrink-0 items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer",
                  isSelected
                    ? "bg-[#122F29] text-[#F6F4EE]"
                    : "bg-white text-[#4E5F5A] border border-[#122F29]/10 hover:text-[#122F29] hover:bg-[#EAE6DC]"
                )}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Scrollable Dashboard Content */}
      <div className="flex-1 overflow-y-auto p-4 sm:p-6">
        {activeTab === "overview" && (
          <OverviewTab
            itinerary={itinerary}
            memory={memory}
            onSelectTab={(t) => onChangeTab(t as DashboardTabId)}
          />
        )}
        {activeTab === "itinerary" && (
          <ItineraryTab
            itinerary={itinerary}
            selectedDay={selectedDay}
            onSelectDay={onSelectDay}
          />
        )}
        {activeTab === "stays" && (
          <StaysTab
            itinerary={itinerary}
            streaming={streaming}
            onAskAction={onAskAction}
          />
        )}
        {activeTab === "transport" && (
          <TransportTab
            itinerary={itinerary}
            streaming={streaming}
            onAskAction={onAskAction}
          />
        )}
        {activeTab === "budget" && <BudgetTab itinerary={itinerary} />}
        {activeTab === "variants" && (
          <VariantsTab
            variants={variants}
            selectedVariant={selectedVariant}
            selectingVariant={selectingVariant}
            onSelectVariant={onSelectVariant}
          />
        )}
        {activeTab === "map" && (
          <MapTab
            itinerary={itinerary}
            selectedDay={selectedDay}
            onSelectDay={onSelectDay}
          />
        )}
      </div>
    </section>
  );
}
