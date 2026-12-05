import {
  CalendarCheck2,
  Compass,
  History,
  MessageSquareText,
  SlidersHorizontal,
  WalletCards,
} from "lucide-react";
import { SectionHeading } from "@/components/shared/SectionHeading";

const FEATURES = [
  {
    id: "conversational",
    title: "Conversational planning",
    description:
      "Describe your trip in plain language. Roamora asks clarifying questions only when essentials are missing and lets you refine any day through chat.",
    icon: MessageSquareText,
    span: "lg:col-span-7",
    tone: "bg-[#122F29] text-[#F6F4EE]",
    mutedTone: "text-[#DCE8DC]/90",
    badge: "Natural dialogue",
  },
  {
    id: "budget",
    title: "Budget-constrained planning",
    description:
      "Every stay, meal, activity, and transfer is summed with contingency so your estimated total stays inside your target spend.",
    icon: WalletCards,
    span: "lg:col-span-5",
    tone: "bg-white text-[#172522] border border-[#122F29]/12",
    mutedTone: "text-[#4E5F5A]",
    badge: "Transparent INR estimates",
  },
  {
    id: "personalized",
    title: "Personalized journeys",
    description:
      "Plans adapt to family size, children's ages, mobility needs, dietary preferences, and your preferred daily pace.",
    icon: Compass,
    span: "lg:col-span-4",
    tone: "bg-white text-[#172522] border border-[#122F29]/12",
    mutedTone: "text-[#4E5F5A]",
    badge: "Companion-aware",
  },
  {
    id: "intelligence",
    title: "Connected travel intelligence",
    description:
      "Coordinates local places, weather forecasts, geographic distances, and regional transfers in one coherent plan.",
    icon: CalendarCheck2,
    span: "lg:col-span-4",
    tone: "bg-[#DCE8DC]/65 text-[#122F29] border border-[#122F29]/10",
    mutedTone: "text-[#172522]/80",
    badge: "Weather & route aware",
  },
  {
    id: "adaptable",
    title: "Adaptable itineraries",
    description:
      "Swap a hotel, drop an activity, or relax a busy afternoon while keeping the rest of your trip and preferences intact.",
    icon: SlidersHorizontal,
    span: "lg:col-span-4",
    tone: "bg-white text-[#172522] border border-[#122F29]/12",
    mutedTone: "text-[#4E5F5A]",
    badge: "Context preserved",
  },
  {
    id: "saved",
    title: "Saved trips & versions",
    description:
      "Every conversation and itinerary revision stays saved in your browser session so you can compare options and pick up where you left off.",
    icon: History,
    span: "lg:col-span-12",
    tone: "bg-[#EFECE3] text-[#122F29] border border-[#122F29]/12",
    mutedTone: "text-[#4E5F5A]",
    badge: "Persistent sessions",
  },
];

export function FeatureBento() {
  return (
    <section
      id="features"
      aria-labelledby="features-heading"
      className="mx-auto max-w-7xl scroll-mt-20 px-4 py-16 sm:px-6 sm:py-24 lg:px-8"
    >
      <SectionHeading
        eyebrow="BUILT FOR REAL TRIPS"
        title="Thoughtful planning without spreadsheet fatigue."
        description="Every part of Roamora is designed to balance discovery, daily comfort, and honest budget clarity."
      />

      <div className="mt-10 grid grid-cols-1 gap-5 lg:grid-cols-12">
        {FEATURES.map((feat) => {
          const Icon = feat.icon;
          const isDark = feat.id === "conversational";
          return (
            <div
              key={feat.id}
              className={`flex flex-col justify-between rounded-3xl p-6 sm:p-7 ${feat.span} ${feat.tone}`}
            >
              <div className="flex items-center justify-between gap-4">
                <div
                  className={
                    isDark
                      ? "flex h-11 w-11 items-center justify-center rounded-2xl bg-[#164E43] text-[#DCE8DC]"
                      : "flex h-11 w-11 items-center justify-center rounded-2xl bg-[#F6F4EE] text-[#122F29]"
                  }
                >
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <span
                  className={
                    isDark
                      ? "rounded-full bg-[#164E43] px-3 py-1 text-xs font-medium text-[#DCE8DC]"
                      : "rounded-full bg-[#F6F4EE] px-3 py-1 text-xs font-medium text-[#122F29]"
                  }
                >
                  {feat.badge}
                </span>
              </div>

              <div className="mt-6">
                <h3 className="font-editorial text-xl font-semibold sm:text-2xl">
                  {feat.title}
                </h3>
                <p className={`mt-2 max-w-2xl text-sm leading-relaxed sm:text-base ${feat.mutedTone}`}>
                  {feat.description}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
