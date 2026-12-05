import { SectionHeading } from "@/components/shared/SectionHeading";

const STEPS = [
  {
    number: "01",
    title: "Tell us about your trip",
    description:
      "Share where you want to go, how many days you have, who is traveling, and your target budget in plain language.",
  },
  {
    number: "02",
    title: "Roamora researches and organizes suitable travel options",
    description:
      "We evaluate local stays, dining, attractions, weather outlook, and realistic travel distances to build feasible day-by-day schedules.",
  },
  {
    number: "03",
    title: "Review, compare and refine your personalized itinerary",
    description:
      "Compare Budget, Balanced, and Comfort options with transparent cost estimates and tweak any stop simply by asking.",
  },
];

export function HowItWorks() {
  return (
    <section
      id="how-it-works"
      aria-labelledby="how-heading"
      className="scroll-mt-20 border-t border-[#122F29]/10 bg-white py-16 sm:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <SectionHeading
          eyebrow="HOW ROAMORA WORKS"
          title="From a single sentence to a grounded travel plan."
          description="No cluttered tabs or guesswork — just a guided conversation backed by transparent cost estimates."
        />

        <ol className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-3">
          {STEPS.map((step) => (
            <li
              key={step.number}
              className="flex flex-col justify-between rounded-3xl border border-[#122F29]/12 bg-[#F6F4EE]/75 p-6 sm:p-7"
            >
              <div>
                <span className="font-mono text-sm font-semibold text-[#C97652]">
                  Step {step.number}
                </span>
                <h3 className="font-editorial mt-3 text-xl font-semibold text-[#122F29] sm:text-2xl">
                  {step.title}
                </h3>
                <p className="mt-3 text-sm leading-relaxed text-[#4E5F5A] sm:text-base">
                  {step.description}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
