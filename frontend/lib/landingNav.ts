export const LANDING_NAV_LINKS = [
  { href: "#explore", label: "Explore" },
  { href: "#features", label: "Features" },
  { href: "#how-it-works", label: "How it works" },
] as const;

export function scrollToPlanComposer(textarea?: HTMLTextAreaElement | null) {
  if (typeof window === "undefined") return;
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const anchor = document.getElementById("plan-composer");
  const header = document.querySelector("header");
  const headerHeight = header ? header.getBoundingClientRect().height : 64;

  if (anchor) {
    const top = Math.max(0, anchor.getBoundingClientRect().top + window.scrollY - headerHeight - 24);
    window.scrollTo({
      top,
      behavior: prefersReduced ? "auto" : "smooth",
    });
  }

  const target =
    textarea ??
    (document.querySelector("#plan-composer textarea") as HTMLTextAreaElement | null);
  if (target) {
    target.focus({ preventScroll: true });
  }
}
