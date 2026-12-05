"use client";

import { Check, Loader2, Sparkles } from "lucide-react";
import type { ItineraryVariantSummary, TripVariant } from "@/types/roamora";
import { formatInr } from "@/lib/workspaceHelpers";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/shared/StateViews";
import { cn } from "@/lib/utils";

interface VariantsTabProps {
  variants: Partial<Record<TripVariant, ItineraryVariantSummary>>;
  selectedVariant: TripVariant;
  selectingVariant: TripVariant | null;
  onSelectVariant: (variant: TripVariant) => void;
}

const ORDERED_VARIANTS: Array<{
  key: TripVariant;
  label: string;
  tagline: string;
}> = [
  {
    key: "budget",
    label: "Budget",
    tagline: "Prioritizes maximum savings with practical stays and shared/public transfers.",
  },
  {
    key: "balanced",
    label: "Balanced",
    tagline: "Best mix of comfort, private transfers, and value within your target spend.",
  },
  {
    key: "comfort",
    label: "Comfort",
    tagline: "Upgraded eco-lodges, private vehicles, and relaxed pacing when budget allows.",
  },
];

export function VariantsTab({
  variants,
  selectedVariant,
  selectingVariant,
  onSelectVariant,
}: VariantsTabProps) {
  const hasAny = Object.keys(variants).length > 0;
  if (!hasAny) {
    return (
      <EmptyState
        title="Variants will appear once an itinerary is generated"
        description="Roamora compares Budget, Balanced, and Comfort options after validating your trip requirements."
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-[#122F29]/12 bg-white px-5 py-3.5">
        <h2 className="font-editorial text-xl font-semibold text-[#122F29]">
          Compare Itinerary Variants
        </h2>
        <p className="text-xs text-[#4E5F5A]">
          Switch between feasible variants without regenerating or losing your conversation.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {ORDERED_VARIANTS.map(({ key, label, tagline }) => {
          const summary = variants[key];
          const isSelected = selectedVariant === key;
          const isAvailable = Boolean(summary?.available);
          const isBusy = selectingVariant === key;

          return (
            <article
              key={key}
              className={cn(
                "flex flex-col justify-between rounded-3xl border p-5 transition-shadow",
                isSelected
                  ? "border-[#122F29] bg-[#122F29] text-[#F6F4EE] shadow-md"
                  : isAvailable
                    ? "border-[#122F29]/12 bg-white text-[#172522]"
                    : "border-[#122F29]/10 bg-[#EFECE3]/60 text-[#4E5F5A]"
              )}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-editorial text-xl font-semibold">{label}</span>
                  {isSelected && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-[#DCE8DC] px-2.5 py-0.5 text-[11px] font-semibold text-[#122F29]">
                      <Check className="h-3 w-3" aria-hidden="true" />
                      Active
                    </span>
                  )}
                </div>

                <p
                  className={cn(
                    "mt-1.5 text-xs leading-relaxed",
                    isSelected ? "text-[#F6F4EE]/85" : "text-[#4E5F5A]"
                  )}
                >
                  {tagline}
                </p>

                {isAvailable && summary ? (
                  <div className="mt-4 space-y-2">
                    <p className="font-editorial text-2xl font-semibold tabular-nums">
                      {formatInr(summary.total_estimated_inr)}
                    </p>
                    <p
                      className={cn(
                        "text-[11px] tabular-nums",
                        isSelected ? "text-[#DCE8DC]" : "text-[#164E43]"
                      )}
                    >
                      Remaining: {formatInr(summary.remaining_budget_inr)}
                    </p>
                    {summary.highlights && summary.highlights.length > 0 && (
                      <ul
                        className={cn(
                          "mt-3 space-y-1 text-xs",
                          isSelected ? "text-[#F6F4EE]/90" : "text-[#4E5F5A]"
                        )}
                      >
                        {summary.highlights.slice(0, 3).map((h) => (
                          <li key={h} className="flex items-start gap-1.5">
                            <Sparkles className="mt-0.5 h-3 w-3 shrink-0 text-[#C97652]" aria-hidden="true" />
                            <span>{h}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ) : (
                  <div className="mt-4 rounded-2xl border border-[#122F29]/10 bg-white/70 p-3 text-xs text-[#4E5F5A]">
                    <p className="font-semibold text-[#122F29]">Unavailable within current constraints</p>
                    <p className="mt-1">
                      {summary?.unavailable_reason ||
                        "No feasible schedule fits this variant under your current budget cap."}
                    </p>
                  </div>
                )}
              </div>

              <div className="mt-5 pt-3 border-t border-current/10">
                <Button
                  type="button"
                  disabled={!isAvailable || isSelected || Boolean(selectingVariant)}
                  onClick={() => onSelectVariant(key)}
                  className={cn(
                    "h-10 w-full rounded-full text-xs font-semibold cursor-pointer",
                    isSelected
                      ? "bg-[#DCE8DC] text-[#122F29] opacity-90"
                      : "bg-[#122F29] text-[#F6F4EE] hover:bg-[#164E43]"
                  )}
                >
                  {isBusy ? (
                    <>
                      <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                      <span>Switching…</span>
                    </>
                  ) : isSelected ? (
                    "Selected"
                  ) : isAvailable ? (
                    `Switch to ${label}`
                  ) : (
                    "Unavailable"
                  )}
                </Button>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
