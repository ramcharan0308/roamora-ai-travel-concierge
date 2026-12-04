"use client";

import { ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";

interface FinalCTAProps {
  onStartPlanning: () => void;
}

export function FinalCTA({ onStartPlanning }: FinalCTAProps) {
  return (
    <section
      aria-labelledby="final-cta-heading"
      className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-24 lg:px-8"
    >
      <div className="rounded-[2rem] bg-[#122F29] px-6 py-12 text-center text-[#F6F4EE] sm:px-12 sm:py-16">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#DCE8DC]">
          READY WHEN YOU ARE
        </p>
        <h2
          id="final-cta-heading"
          className="font-editorial mx-auto mt-3 max-w-2xl text-3xl font-semibold tracking-tight sm:text-5xl"
        >
          Your next adventure is one conversation away.
        </h2>
        <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-[#F6F4EE]/85 sm:text-base">
          Start with a destination, a budget, or a rough idea — Roamora keeps every detail
          organized and saved in your browser session.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <Button
            type="button"
            onClick={onStartPlanning}
            className="h-12 rounded-full bg-[#F6F4EE] px-7 text-sm font-semibold text-[#122F29] hover:bg-[#DCE8DC] cursor-pointer"
          >
            <span>Start planning</span>
            <ArrowRight className="ml-2 h-4 w-4" aria-hidden="true" />
          </Button>
        </div>
      </div>
    </section>
  );
}
