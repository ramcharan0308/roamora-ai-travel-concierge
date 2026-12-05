"use client";

import { useState } from "react";
import Link from "next/link";
import { Menu, X, Compass } from "lucide-react";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";
import { Button } from "@/components/ui/button";

import { LANDING_NAV_LINKS, scrollToPlanComposer } from "@/lib/landingNav";

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-[#122F29]/10 bg-[#F6F4EE]/92 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F6F4EE]"
          aria-label="Roamora home"
        >
          <RoamoraLogo variant="dark" />
        </Link>

        <nav aria-label="Primary navigation" className="hidden items-center gap-8 md:flex">
          {LANDING_NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-[#172522]/85 transition-colors hover:text-[#122F29] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] focus-visible:rounded-md px-1 py-0.5"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <Link
            href="/chat"
            className="inline-flex h-10 items-center gap-2 rounded-full px-4 text-sm font-medium text-[#122F29] transition-colors hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43]"
          >
            <Compass className="h-4 w-4 text-[#164E43]" aria-hidden="true" />
            <span>My trips</span>
          </Link>
          <Button
            asChild
            className="h-10 rounded-full bg-[#122F29] px-5 text-sm font-medium text-[#F6F4EE] hover:bg-[#164E43]"
          >
            <a
              href="#plan-composer"
              onClick={(e) => {
                e.preventDefault();
                scrollToPlanComposer();
              }}
            >
              Start planning
            </a>
          </Button>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={mobileOpen}
          aria-controls="mobile-nav-panel"
          className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#122F29]/15 bg-white text-[#122F29] md:hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer"
        >
          {mobileOpen ? (
            <X className="h-5 w-5" aria-hidden="true" />
          ) : (
            <Menu className="h-5 w-5" aria-hidden="true" />
          )}
        </button>
      </div>

      {mobileOpen && (
        <div
          id="mobile-nav-panel"
          className="absolute inset-x-0 top-full border-t border-[#122F29]/10 bg-[#F6F4EE] px-4 py-5 shadow-lg md:hidden"
        >
          <nav aria-label="Mobile navigation" className="flex flex-col gap-3">
            {LANDING_NAV_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-xl px-3 py-2.5 text-base font-medium text-[#172522] hover:bg-[#EAE6DC]"
              >
                {link.label}
              </a>
            ))}
            <Link
              href="/chat"
              onClick={() => setMobileOpen(false)}
              className="flex items-center gap-2 rounded-xl px-3 py-2.5 text-base font-medium text-[#122F29] hover:bg-[#EAE6DC]"
            >
              <Compass className="h-4 w-4 text-[#164E43]" aria-hidden="true" />
              <span>My trips</span>
            </Link>
            <Button
              asChild
              className="mt-2 h-11 w-full rounded-full bg-[#122F29] text-[#F6F4EE] hover:bg-[#164E43]"
            >
              <a
                href="#plan-composer"
                onClick={(e) => {
                  e.preventDefault();
                  setMobileOpen(false);
                  window.requestAnimationFrame(() => scrollToPlanComposer());
                }}
              >
                Start planning
              </a>
            </Button>
          </nav>
        </div>
      )}
    </header>
  );
}
