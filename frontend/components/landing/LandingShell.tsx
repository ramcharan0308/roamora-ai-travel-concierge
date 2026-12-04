"use client";

import * as React from "react";
import { Navbar } from "@/components/landing/Navbar";
import { HeroSection } from "@/components/landing/HeroSection";
import { SuggestedJourneys } from "@/components/landing/SuggestedJourneys";
import { ProductPreview } from "@/components/landing/ProductPreview";
import { FeatureBento } from "@/components/landing/FeatureBento";
import { HowItWorks } from "@/components/landing/HowItWorks";
import { FinalCTA } from "@/components/landing/FinalCTA";
import { Footer } from "@/components/landing/Footer";

export function LandingShell() {
  const [promptValue, setPromptValue] = React.useState("");
  const composerRef = React.useRef<HTMLTextAreaElement | null>(null);

  const focusComposerWithPrompt = (nextPrompt?: string) => {
    if (nextPrompt !== undefined) {
      setPromptValue(nextPrompt);
    }
    const el = composerRef.current;
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      window.setTimeout(() => el.focus(), 180);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F6F4EE] text-[#172522]">
      <Navbar />
      <main className="flex-1">
        <HeroSection
          promptValue={promptValue}
          onPromptChange={setPromptValue}
          composerRef={composerRef}
        />
        <SuggestedJourneys onSelectPrompt={(prompt) => focusComposerWithPrompt(prompt)} />
        <ProductPreview />
        <FeatureBento />
        <HowItWorks />
        <FinalCTA onStartPlanning={() => focusComposerWithPrompt()} />
      </main>
      <Footer />
    </div>
  );
}
