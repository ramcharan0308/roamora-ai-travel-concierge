import type { Metadata, Viewport } from "next";
import { Fraunces, Plus_Jakarta_Sans, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { MotionProvider } from "@/components/shared/MotionProvider";
import { ToastProvider } from "@/components/ui/toast";

const fraunces = Fraunces({
  subsets: ["latin"],
  variable: "--font-fraunces",
  display: "swap",
});

const plusJakartaSans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-jakarta",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains-mono",
  display: "swap",
});

export const viewport: Viewport = {
  themeColor: "#122F29",
  width: "device-width",
  initialScale: 1,
};

export const metadata: Metadata = {
  title: {
    default: "Roamora — Intelligent AI Travel Concierge",
    template: "%s | Roamora",
  },
  description:
    "Roamora is an intelligent AI travel concierge that creates personalized itineraries, recommends stays and transport, and helps you plan journeys within your estimated budget.",
  keywords: [
    "AI travel concierge",
    "travel itinerary planner",
    "Kerala trip planner",
    "budget travel planner",
    "Roamora",
  ],
  openGraph: {
    title: "Roamora — Less planning. More exploring.",
    description:
      "Tell us where you want to go, what you love, and how much you want to spend. Roamora brings it together into a personalized travel plan.",
    type: "website",
    siteName: "Roamora",
    images: [
      {
        url: "/destinations/kerala-hero.png",
        width: 1200,
        height: 675,
        alt: "Kerala backwaters at morning light — Roamora AI Travel Concierge",
      },
    ],
  },
  robots: {
    index: true,
    follow: true,
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        className={`${fraunces.variable} ${plusJakartaSans.variable} ${jetbrainsMono.variable} antialiased selection:bg-[#DCE8DC] selection:text-[#122F29]`}
        suppressHydrationWarning
      >
        <MotionProvider>
          <ToastProvider>{children}</ToastProvider>
        </MotionProvider>
      </body>
    </html>
  );
}
