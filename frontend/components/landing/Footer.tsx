import Link from "next/link";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";

export function Footer() {
  return (
    <footer className="border-t border-[#122F29]/12 bg-[#EFECE3]/65 text-[#172522]">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-12">
          <div className="md:col-span-5">
            <RoamoraLogo variant="dark" />
            <p className="mt-3 max-w-sm text-sm leading-relaxed text-[#4E5F5A]">
              Less planning. More exploring. Personalized, budget-aware travel itineraries built
              through natural conversation.
            </p>
          </div>

          <div className="md:col-span-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#122F29]">
              Navigation
            </h3>
            <ul className="mt-3 space-y-2 text-sm text-[#4E5F5A]">
              <li>
                <a href="#explore" className="hover:text-[#122F29]">
                  Explore
                </a>
              </li>
              <li>
                <a href="#how-it-works" className="hover:text-[#122F29]">
                  How it works
                </a>
              </li>
              <li>
                <a href="#features" className="hover:text-[#122F29]">
                  Features
                </a>
              </li>
              <li>
                <Link href="/chat" className="hover:text-[#122F29]">
                  My trips
                </Link>
              </li>
              <li>
                <Link href="/legacy" className="hover:text-[#122F29]">
                  Quick weather &amp; map view
                </Link>
              </li>
            </ul>
          </div>

          <div className="md:col-span-4 space-y-4">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#122F29]">
                Data &amp; Pricing Transparency
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#4E5F5A]">
                Trip budgets are illustrative estimates in INR (₹) with contingency buffers, not
                guaranteed live booking prices or reservations.
              </p>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#122F29]">
                Anonymous Saved Sessions
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#4E5F5A]">
                Saved trips use an anonymous signed HttpOnly browser cookie so only your browser
                can reopen or edit your conversations without requiring an account.
              </p>
            </div>
          </div>
        </div>

        <div className="mt-10 border-t border-[#122F29]/10 pt-6 text-xs text-[#4E5F5A]">
          Roamora — Intelligent AI Travel Concierge
        </div>
      </div>
    </footer>
  );
}
