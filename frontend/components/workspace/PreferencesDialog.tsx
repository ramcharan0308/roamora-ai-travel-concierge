"use client";

import * as React from "react";
import type { BudgetScope, TravelPace, TripMemory, TripRequest } from "@/types/roamora";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface PreferencesDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  tripRequest: TripRequest | null;
  memory: TripMemory | null;
  streaming: boolean;
  onApplyPreferences: (message: string) => void;
}

export function PreferencesDialog({
  open,
  onOpenChange,
  tripRequest,
  memory,
  streaming,
  onApplyPreferences,
}: PreferencesDialogProps) {
  if (!open) return null;

  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="Trip Preferences & Assumptions"
      description="Changes are sent through Roamora's conversational planner so your itinerary and memory stay in sync."
    >
      <PreferencesForm
        tripRequest={tripRequest}
        memory={memory}
        streaming={streaming}
        onCancel={() => onOpenChange(false)}
        onApply={(msg) => {
          onOpenChange(false);
          onApplyPreferences(msg);
        }}
      />
    </Dialog>
  );
}

function PreferencesForm({
  tripRequest,
  memory,
  streaming,
  onCancel,
  onApply,
}: {
  tripRequest: TripRequest | null;
  memory: TripMemory | null;
  streaming: boolean;
  onCancel: () => void;
  onApply: (message: string) => void;
}) {
  const [adults, setAdults] = React.useState(String(tripRequest?.adults ?? 2));
  const [children, setChildren] = React.useState(String(tripRequest?.children ?? 0));
  const [seniors, setSeniors] = React.useState(String(tripRequest?.seniors ?? 0));
  const [budgetInr, setBudgetInr] = React.useState(String(tripRequest?.budget_inr ?? 50000));
  const [durationDays, setDurationDays] = React.useState(String(tripRequest?.duration_days ?? 5));
  const [pace, setPace] = React.useState<TravelPace>(tripRequest?.pace ?? "moderate");
  const [budgetScope, setBudgetScope] = React.useState<BudgetScope>(
    tripRequest?.budget_scope ?? "destination_only"
  );
  const [vegetarian, setVegetarian] = React.useState(
    Boolean(tripRequest?.dietary_restrictions?.some((d) => d.toLowerCase().includes("veg")))
  );
  const [lowMobility, setLowMobility] = React.useState(
    Boolean(tripRequest?.mobility_requirements?.length)
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (streaming) return;

    const parts: string[] = [
      `Update my trip preferences: ${durationDays || 5} days`,
      `${adults || 2} adults`,
    ];
    if (Number(children) > 0) parts.push(`${children} children`);
    if (Number(seniors) > 0) parts.push(`${seniors} seniors`);
    if (Number(budgetInr) > 0) parts.push(`budget ₹${Number(budgetInr).toLocaleString("en-IN")}`);
    parts.push(
      budgetScope === "door_to_door" ? "door-to-door travel" : "within destination only"
    );
    parts.push(`${pace} pace`);
    if (vegetarian) parts.push("vegetarian meals");
    if (lowMobility) parts.push("low walking mobility friendly");

    onApply(parts.join(", ") + ".");
  };

  return (
      <form onSubmit={handleSubmit} className="space-y-4 text-xs">
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label htmlFor="pref-adults" className="block font-semibold text-[#122F29] mb-1">
              Adults
            </label>
            <Input
              id="pref-adults"
              type="number"
              min={1}
              max={20}
              value={adults}
              onChange={(e) => setAdults(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="pref-children" className="block font-semibold text-[#122F29] mb-1">
              Children
            </label>
            <Input
              id="pref-children"
              type="number"
              min={0}
              max={20}
              value={children}
              onChange={(e) => setChildren(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="pref-seniors" className="block font-semibold text-[#122F29] mb-1">
              Seniors
            </label>
            <Input
              id="pref-seniors"
              type="number"
              min={0}
              max={20}
              value={seniors}
              onChange={(e) => setSeniors(e.target.value)}
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="pref-budget" className="block font-semibold text-[#122F29] mb-1">
              Max Budget (INR ₹)
            </label>
            <Input
              id="pref-budget"
              type="number"
              min={1000}
              step={500}
              value={budgetInr}
              onChange={(e) => setBudgetInr(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="pref-days" className="block font-semibold text-[#122F29] mb-1">
              Duration (Days)
            </label>
            <Input
              id="pref-days"
              type="number"
              min={1}
              max={14}
              value={durationDays}
              onChange={(e) => setDurationDays(e.target.value)}
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="pref-pace" className="block font-semibold text-[#122F29] mb-1">
              Pacing
            </label>
            <select
              id="pref-pace"
              value={pace}
              onChange={(e) => setPace(e.target.value as TravelPace)}
              className="h-11 w-full rounded-xl border border-border bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="relaxed">Relaxed</option>
              <option value="moderate">Moderate</option>
              <option value="packed">Packed</option>
            </select>
          </div>
          <div>
            <label htmlFor="pref-scope" className="block font-semibold text-[#122F29] mb-1">
              Budget Scope
            </label>
            <select
              id="pref-scope"
              value={budgetScope}
              onChange={(e) => setBudgetScope(e.target.value as BudgetScope)}
              className="h-11 w-full rounded-xl border border-border bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="destination_only">Within destination</option>
              <option value="door_to_door">Door-to-door</option>
            </select>
          </div>
        </div>

        <div className="flex flex-wrap gap-4 pt-1">
          <label className="inline-flex items-center gap-2 text-sm text-[#172522] cursor-pointer">
            <input
              type="checkbox"
              checked={vegetarian}
              onChange={(e) => setVegetarian(e.target.checked)}
              className="h-4 w-4 accent-[#122F29]"
            />
            <span>Vegetarian preference</span>
          </label>
          <label className="inline-flex items-center gap-2 text-sm text-[#172522] cursor-pointer">
            <input
              type="checkbox"
              checked={lowMobility}
              onChange={(e) => setLowMobility(e.target.checked)}
              className="h-4 w-4 accent-[#122F29]"
            />
            <span>Low-walking / mobility friendly</span>
          </label>
        </div>

        {memory?.rejected_candidates && memory.rejected_candidates.length > 0 && (
          <p className="rounded-xl bg-[#F6F4EE] px-3 py-2 text-[11px] text-[#4E5F5A]">
            Excluded items: <strong className="text-[#122F29]">{memory.rejected_candidates.join(", ")}</strong>
          </p>
        )}

        <div className="flex justify-end gap-2 pt-2">
          <Button
            type="button"
            variant="outline"
            onClick={onCancel}
            className="rounded-full cursor-pointer"
          >
            Cancel
          </Button>
          <Button
            type="submit"
            disabled={streaming}
            className="rounded-full bg-[#122F29] text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
          >
            Apply &amp; update plan
          </Button>
        </div>
      </form>
  );
}
