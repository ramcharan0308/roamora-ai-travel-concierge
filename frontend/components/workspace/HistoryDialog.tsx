"use client";

import type { ItineraryVersionEntry } from "@/lib/chatApi";
import { formatInr } from "@/lib/workspaceHelpers";
import { Dialog } from "@/components/ui/dialog";

interface HistoryDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  versions: ItineraryVersionEntry[];
  activeItineraryId?: string | null;
}

export function HistoryDialog({
  open,
  onOpenChange,
  versions,
  activeItineraryId,
}: HistoryDialogProps) {
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="Itinerary Version History"
      description="Read-only audit log of generated itinerary versions and variants for this trip."
    >
      {versions.length === 0 ? (
        <p className="text-sm text-[#4E5F5A]">No saved itinerary versions yet.</p>
      ) : (
        <ul className="max-h-80 space-y-2 overflow-y-auto pr-1">
          {versions.map((v) => {
            const isCurrent = v.id === activeItineraryId;
            return (
              <li
                key={v.id}
                className="flex items-center justify-between gap-3 rounded-2xl border border-[#122F29]/12 bg-[#F6F4EE]/70 px-4 py-3 text-xs"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-[#122F29]">
                      Version {v.version} · <span className="capitalize">{v.variant}</span>
                    </span>
                    {isCurrent && (
                      <span className="rounded-full bg-[#122F29] px-2 py-0.5 text-[10px] font-semibold text-[#F6F4EE]">
                        Active
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 text-[11px] text-[#4E5F5A]">
                    {new Date(v.created_at).toLocaleString("en-IN", {
                      month: "short",
                      day: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}{" "}
                    · {v.validation_status}
                  </p>
                </div>

                <span className="font-editorial text-base font-semibold text-[#122F29] tabular-nums">
                  {formatInr(v.total_estimated_inr)}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </Dialog>
  );
}
