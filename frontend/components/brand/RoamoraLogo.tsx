import { cn } from "@/lib/utils";

interface RoamoraLogoProps {
  variant?: "dark" | "light";
  showWordmark?: boolean;
  className?: string;
}

export function RoamoraLogo({
  variant = "dark",
  showWordmark = true,
  className,
}: RoamoraLogoProps) {
  const isLight = variant === "light";
  const boxFill = isLight ? "#F6F4EE" : "#122F29";
  const letterFill = isLight ? "#122F29" : "#F6F4EE";
  const textColor = isLight ? "text-[#F6F4EE]" : "text-[#122F29]";

  return (
    <span className={cn("inline-flex items-center gap-2.5 select-none", className)}>
      <svg
        width="34"
        height="34"
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect width="40" height="40" rx="10" fill={boxFill} />
        <path
          d="M11 29V11H21.2C24.9555 11 27.5 13.3 27.5 16.65C27.5 19.35 25.65 21.35 22.8 22L28.5 29H23.7L18.6 22.45H15V29H11ZM15 19.25H20.7C22.45 19.25 23.5 18.25 23.5 16.75C23.5 15.25 22.45 14.25 20.7 14.25H15V19.25Z"
          fill={letterFill}
        />
        <circle cx="29.5" cy="11.5" r="2.75" fill="#C97652" />
      </svg>
      {showWordmark && (
        <span
          className={cn(
            "font-editorial text-xl font-semibold tracking-tight leading-none",
            textColor
          )}
        >
          Roamora
        </span>
      )}
    </span>
  );
}
