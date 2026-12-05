"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Printer } from "lucide-react";
import { getSession, type ChatSessionDetail } from "@/lib/chatApi";
import {
  extractStayGroups,
  extractTransportSegments,
  formatInr,
  reconcileBudget,
} from "@/lib/workspaceHelpers";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/shared/StateViews";

export default function PrintItineraryPage() {
  const params = useParams<{ sessionId: string }>();
  const sessionId = typeof params?.sessionId === "string" ? params.sessionId : "";

  const [session, setSession] = React.useState<ChatSessionDetail | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    if (!sessionId) return;
    let active = true;
    getSession(sessionId)
      .then((detail) => {
        if (active) setSession(detail);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load itinerary.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [sessionId]);

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl p-8 text-sm text-[#4E5F5A]">
        Preparing printable itinerary…
      </div>
    );
  }

  if (error || !session || !session.selected_itinerary) {
    return (
      <div className="mx-auto max-w-4xl p-8 space-y-4">
        <ErrorState
          title="No validated itinerary to export"
          message={error || "Generate a validated itinerary in your trip session before printing."}
        />
        <Link
          href={`/chat/${encodeURIComponent(sessionId)}`}
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#122F29] hover:underline"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>Return to workspace</span>
        </Link>
      </div>
    );
  }

  const itin = session.selected_itinerary;
  const req = itin.trip_request;
  const budget = reconcileBudget(itin);
  const stays = extractStayGroups(itin);
  const transports = extractTransportSegments(itin);
  const exportedDate = new Date().toLocaleDateString("en-IN", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });

  return (
    <div className="min-h-screen bg-[#F6F4EE] py-8 px-4 print:bg-white print:p-0 text-[#172522]">
      {/* Non-print toolbar */}
      <div className="mx-auto mb-6 flex max-w-4xl items-center justify-between gap-4 print:hidden">
        <Link
          href={`/chat/${encodeURIComponent(sessionId)}`}
          className="inline-flex items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-white px-4 py-2 text-xs font-semibold text-[#122F29] hover:bg-[#EAE6DC]"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Back to workspace</span>
        </Link>

        <Button
          type="button"
          onClick={() => window.print()}
          className="rounded-full bg-[#122F29] px-5 text-xs font-semibold text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
        >
          <Printer className="mr-2 h-4 w-4" aria-hidden="true" />
          <span>Print / Save as PDF</span>
        </Button>
      </div>

      {/* A4 Printable Travel Document */}
      <article className="mx-auto max-w-4xl rounded-3xl border border-[#122F29]/12 bg-white p-8 shadow-sm print:max-w-none print:rounded-none print:border-0 print:shadow-none">
        <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[#122F29]/15 pb-6">
          <div>
            <RoamoraLogo variant="dark" />
            <h1 className="font-editorial mt-4 text-3xl font-semibold text-[#122F29]">
              {session.title}
            </h1>
            <p className="mt-1 text-sm text-[#4E5F5A]">
              {itin.days.length}-Day {req.destination} Itinerary ·{" "}
              <span className="capitalize">{itin.variant}</span> Variant · Version {itin.version}
            </p>
          </div>
          <div className="text-left sm:text-right text-xs text-[#4E5F5A] space-y-1">
            <p>
              Travelers: <strong className="text-[#122F29]">{(req.adults ?? 0) + req.children + req.seniors}</strong>{" "}
              ({req.adults ?? 0}A{req.children ? `, ${req.children}C` : ""}{req.seniors ? `, ${req.seniors}S` : ""})
            </p>
            <p>
              Scope: <strong className="text-[#122F29] capitalize">{req.budget_scope.replace("_", " ")}</strong>
            </p>
            <p>Exported: {exportedDate}</p>
          </div>
        </header>

        {/* Budget Summary */}
        <section className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-xl border border-[#122F29]/10 p-3">
            <p className="text-[11px] text-[#4E5F5A]">Estimated Total</p>
            <p className="font-editorial text-xl font-semibold text-[#122F29] tabular-nums">
              {formatInr(budget.totalEstimatedInr)}
            </p>
          </div>
          <div className="rounded-xl border border-[#122F29]/10 p-3">
            <p className="text-[11px] text-[#4E5F5A]">Max Budget</p>
            <p className="font-editorial text-xl font-semibold text-[#122F29] tabular-nums">
              {formatInr(budget.maxBudgetInr)}
            </p>
          </div>
          <div className="rounded-xl border border-[#122F29]/10 p-3">
            <p className="text-[11px] text-[#4E5F5A]">Remaining Buffer</p>
            <p className="font-editorial text-xl font-semibold text-[#164E43] tabular-nums">
              {formatInr(budget.remainingBudgetInr)}
            </p>
          </div>
          <div className="rounded-xl border border-[#122F29]/10 p-3">
            <p className="text-[11px] text-[#4E5F5A]">Contingency</p>
            <p className="font-editorial text-xl font-semibold text-[#122F29] tabular-nums">
              {formatInr(budget.contingencyInr)}
            </p>
          </div>
        </section>

        {/* Day-by-Day Schedule */}
        <section className="mt-8 space-y-5">
          <h2 className="font-editorial text-xl font-semibold text-[#122F29]">
            Day-by-Day Schedule
          </h2>
          {itin.days.map((day) => (
            <div
              key={day.day_number}
              className="break-inside-avoid rounded-2xl border border-[#122F29]/12 p-4"
            >
              <div className="flex items-center justify-between border-b border-[#122F29]/10 pb-2">
                <h3 className="font-editorial text-lg font-semibold text-[#122F29]">
                  Day {day.day_number} · {day.primary_destination}
                </h3>
                <span className="text-sm font-semibold text-[#122F29] tabular-nums">
                  {formatInr(day.day_total_inr)}
                </span>
              </div>
              <ul className="mt-2.5 divide-y divide-[#122F29]/8 text-xs">
                {day.items.map((item) => (
                  <li key={item.item_id} className="flex items-center justify-between gap-4 py-2">
                    <div>
                      <span className="font-mono text-[11px] text-[#4E5F5A] mr-2 tabular-nums">
                        {item.start_time}–{item.end_time}
                      </span>
                      <span className="font-semibold text-[#122F29]">{item.title}</span>
                      <span className="ml-2 text-[#4E5F5A] capitalize">({item.category.replace("_", " ")})</span>
                    </div>
                    <span className="shrink-0 font-semibold text-[#122F29] tabular-nums">
                      {item.cost_item.subtotal_inr === 0
                        ? "Free"
                        : formatInr(item.cost_item.subtotal_inr)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>

        {/* Stays & Transport Summary */}
        <section className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2 break-inside-avoid">
          <div>
            <h2 className="font-editorial text-lg font-semibold text-[#122F29]">
              Accommodations
            </h2>
            <ul className="mt-2 space-y-2 text-xs">
              {stays.map((s) => (
                <li key={`${s.candidateId}-${s.destination}`} className="flex justify-between gap-2">
                  <span>
                    <strong>{s.title}</strong> ({s.destination}, {s.nightCount} nights, {s.rooms} rooms)
                  </span>
                  <span className="font-semibold tabular-nums">{formatInr(s.totalInr)}</span>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h2 className="font-editorial text-lg font-semibold text-[#122F29]">
              Transportation
            </h2>
            <ul className="mt-2 space-y-2 text-xs">
              {transports.map((t) => (
                <li key={`${t.dayNumber}-${t.itemId}`} className="flex justify-between gap-2">
                  <span>
                    Day {t.dayNumber}: <strong>{t.title}</strong>
                  </span>
                  <span className="font-semibold tabular-nums">{formatInr(t.subtotalInr)}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <footer className="mt-8 border-t border-[#122F29]/12 pt-4 text-[11px] text-[#4E5F5A] space-y-1">
          <p>
            <strong>Disclaimer:</strong> Prices are indicative planning estimates, not live
            booking quotes. Reference availability and weather advisories should be reconfirmed
            prior to travel.
          </p>
          {itin.source_attribution.length > 0 && (
            <p>Sources: {itin.source_attribution.join(", ")}</p>
          )}
        </footer>
      </article>
    </div>
  );
}
