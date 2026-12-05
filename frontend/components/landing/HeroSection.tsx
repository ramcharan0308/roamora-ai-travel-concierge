"use client";

import * as React from "react";
import Image from "next/image";
import { motion } from "framer-motion";
import { MapPin } from "lucide-react";
import { TravelPromptComposer } from "@/components/landing/TravelPromptComposer";

interface HeroSectionProps {
  promptValue: string;
  onPromptChange: (value: string) => void;
  composerRef: React.RefObject<HTMLTextAreaElement | null>;
}

export function HeroSection({
  promptValue,
  onPromptChange,
  composerRef,
}: HeroSectionProps) {
  return (
    <section
      aria-labelledby="hero-heading"
      className="relative overflow-hidden bg-[#122F29] text-[#F6F4EE]"
    >
      {/* Editorial backdrop image with Deep Forest protective scrim & fallback */}
      <div className="absolute inset-0">
        <Image
          src="/destinations/kerala-hero.webp"
          alt="Illustrative morning view of Kerala backwaters framed by coconut palms"
          fill
          priority
          sizes="100vw"
          className="object-cover object-center opacity-70"
        />
        <div
          aria-hidden="true"
          className="absolute inset-0 bg-gradient-to-b from-[#122F29]/70 via-[#122F29]/55 to-[#122F29]/88"
        />
      </div>

      <div className="relative mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 sm:pb-24 sm:pt-20 lg:px-8 lg:pb-28 lg:pt-24">
        <div className="max-w-3xl">
          <motion.p
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="text-xs font-semibold uppercase tracking-[0.22em] text-[#DCE8DC]"
          >
            THE INTELLIGENT WAY TO TRAVEL
          </motion.p>

          <motion.h1
            id="hero-heading"
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.06 }}
            className="font-editorial mt-4 text-4xl font-semibold tracking-tight text-[#F6F4EE] sm:text-6xl lg:text-[4.25rem] lg:leading-[1.06]"
          >
            Less planning.{" "}
            <span className="text-[#DCE8DC]">More exploring.</span>
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.12 }}
            className="mt-5 max-w-2xl text-base leading-relaxed text-[#F6F4EE]/90 sm:text-xl"
          >
            Tell us where you want to go, what you love and how much you want to spend.
            Roamora brings it together into a personalized travel plan.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.18 }}
            className="mt-8 sm:mt-10"
          >
            <TravelPromptComposer
              promptValue={promptValue}
              onPromptChange={onPromptChange}
              composerRef={composerRef}
            />
          </motion.div>

          <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-[#DCE8DC]/90 sm:text-sm">
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5 text-[#C97652]" aria-hidden="true" />
              <span>Full budget-validated planning across Kochi, Munnar &amp; Alleppey</span>
            </span>
            <span className="text-[#F6F4EE]/50" aria-hidden="true">·</span>
            <span>Illustrative estimates in INR (₹) with contingency</span>
          </div>
        </div>
      </div>
    </section>
  );
}
