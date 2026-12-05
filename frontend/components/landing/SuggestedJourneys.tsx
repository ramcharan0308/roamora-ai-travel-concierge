"use client";

import Image from "next/image";
import { ArrowUpRight, Clock, Compass } from "lucide-react";
import { SectionHeading } from "@/components/shared/SectionHeading";
import { Badge } from "@/components/ui/badge";

interface DestinationCard {
  id: string;
  name: string;
  region: string;
  theme: string;
  duration: string;
  description: string;
  image: string;
  imageAlt: string;
  prompt: string;
  featured?: boolean;
}

const DESTINATIONS: DestinationCard[] = [
  {
    id: "kochi",
    name: "Kochi",
    region: "Coastal Kerala",
    theme: "Heritage & Culture",
    duration: "2–3 days",
    description:
      "Waterfront fort walks, historic spice quarters, Chinese fishing nets at dusk, and relaxed Malabar dining.",
    image: "/destinations/kochi-heritage.webp",
    imageAlt: "Illustrative golden-hour view of Fort Kochi Chinese fishing nets and coastal heritage roofs",
    prompt: "Plan a 3-day heritage and food trip to Kochi for two under ₹28,000.",
    featured: true,
  },
  {
    id: "munnar",
    name: "Munnar",
    region: "Western Ghats",
    theme: "Nature & Mountains",
    duration: "2–3 days",
    description:
      "Misty tea ridges, cool mountain mornings, Eravikulam viewpoints, and quiet eco-lodge stays.",
    image: "/destinations/munnar-tea.webp",
    imageAlt: "Illustrative sunrise over misty emerald tea plantations in Munnar",
    prompt: "Plan a relaxing 3-day Munnar mountain getaway for two under ₹30,000.",
  },
  {
    id: "alleppey",
    name: "Alleppey",
    region: "Backwater Lagoons",
    theme: "Beaches & Backwaters",
    duration: "1–2 days",
    description:
      "Palm-fringed canals, calm shikara cruises, lakeside homestays, and unhurried coastal evenings.",
    image: "/destinations/alleppey-backwaters.webp",
    imageAlt: "Illustrative morning view of a wooden boat gliding along palm-lined Alleppey backwaters",
    prompt: "Plan a 2-day Alleppey backwaters escape on a budget under ₹18,000.",
  },
];

interface SuggestedJourneysProps {
  onSelectPrompt: (prompt: string) => void;
}

export function SuggestedJourneys({ onSelectPrompt }: SuggestedJourneysProps) {
  return (
    <section
      id="explore"
      aria-labelledby="explore-heading"
      className="mx-auto max-w-7xl scroll-mt-20 px-4 py-16 sm:px-6 sm:py-22 lg:px-8"
    >
      <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
        <SectionHeading
          eyebrow="CURATED REGIONS"
          title="Find your kind of adventure."
          description="Explore Kerala's coastal heritage, high-range tea valleys, and calm backwaters with verified local stays, meals, and transfers."
        />
        <p className="text-xs font-medium text-[#4E5F5A] md:max-w-xs md:text-right">
          Budget-validated itineraries are currently powered for Kochi, Munnar, and Alleppey.
        </p>
      </div>

      {/* Asymmetric editorial grid */}
      <div className="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-12">
        {DESTINATIONS.map((dest) => (
          <article
            key={dest.id}
            className={
              dest.featured
                ? "group flex flex-col overflow-hidden rounded-3xl border border-[#122F29]/12 bg-white transition-shadow hover:shadow-lg lg:col-span-6"
                : "group flex flex-col overflow-hidden rounded-3xl border border-[#122F29]/12 bg-white transition-shadow hover:shadow-lg lg:col-span-3"
            }
          >
            <div className="relative aspect-[4/3] w-full overflow-hidden bg-[#122F29]/10">
              <Image
                src={dest.image}
                alt={dest.imageAlt}
                fill
                sizes={dest.featured ? "(max-width: 1024px) 100vw, 50vw" : "(max-width: 1024px) 100vw, 25vw"}
                className="object-cover transition-transform duration-500 group-hover:scale-[1.03]"
              />
              <div className="absolute left-4 top-4">
                <Badge className="rounded-full border-0 bg-[#F6F4EE]/92 px-3 py-1 text-xs font-medium text-[#122F29] backdrop-blur-xs">
                  {dest.theme}
                </Badge>
              </div>
            </div>

            <div className="flex flex-1 flex-col justify-between p-6">
              <div>
                <div className="flex items-center justify-between gap-2 text-xs font-medium text-[#4E5F5A]">
                  <span>{dest.region}</span>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5 text-[#C97652]" aria-hidden="true" />
                    {dest.duration}
                  </span>
                </div>
                <h3 className="font-editorial mt-2 text-2xl font-semibold text-[#122F29]">
                  {dest.name}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[#4E5F5A]">
                  {dest.description}
                </p>
              </div>

              <div className="mt-6 pt-4 border-t border-[#122F29]/10">
                <button
                  type="button"
                  onClick={() => onSelectPrompt(dest.prompt)}
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#122F29] transition-colors hover:text-[#164E43] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] focus-visible:rounded-md cursor-pointer"
                >
                  <span>Use this journey idea</span>
                  <ArrowUpRight className="h-4 w-4 text-[#C97652]" aria-hidden="true" />
                </button>
              </div>
            </div>
          </article>
        ))}
      </div>

      {/* Inspiration teaser bar (clearly distinguished from full Kerala budget support) */}
      <div className="mt-6 flex flex-col items-start justify-between gap-3 rounded-2xl border border-[#122F29]/10 bg-[#EAE6DC]/65 px-5 py-4 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3 text-sm text-[#172522]">
          <Compass className="h-4 w-4 shrink-0 text-[#164E43]" aria-hidden="true" />
          <span>
            <strong className="font-semibold text-[#122F29]">Combined Kerala circuit:</strong>{" "}
            Combine Kochi, Munnar, and Alleppey in one 5-day family itinerary under ₹50,000.
          </span>
        </div>
        <button
          type="button"
          onClick={() =>
            onSelectPrompt(
              "Plan a 5-day family trip to Kerala under ₹50,000 for 2 adults and 2 children starting and finishing in Kochi."
            )
          }
          className="shrink-0 rounded-full bg-[#122F29] px-4 py-2 text-xs font-semibold text-[#F6F4EE] transition-colors hover:bg-[#164E43] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
        >
          Load 5-day circuit
        </button>
      </div>
    </section>
  );
}
