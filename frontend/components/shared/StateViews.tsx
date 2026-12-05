import { AlertCircle, Compass } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export function EmptyState({
  title,
  description,
  actionLabel,
  onAction,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center rounded-2xl border border-border bg-card px-6 py-12 text-center",
        className
      )}
    >
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-[#DCE8DC] text-[#122F29]">
        <Compass className="h-5 w-5" aria-hidden="true" />
      </div>
      <h3 className="font-editorial mt-4 text-xl font-semibold text-[#122F29]">
        {title}
      </h3>
      <p className="mt-2 max-w-md text-sm leading-relaxed text-[#4E5F5A]">
        {description}
      </p>
      {actionLabel && onAction && (
        <Button onClick={onAction} className="mt-6 rounded-full bg-[#122F29] text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer">
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  className?: string;
}

export function ErrorState({
  title = "Unable to load travel data",
  message,
  onRetry,
  className,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className={cn(
        "flex flex-col items-start gap-3 rounded-2xl border border-[#B91C1C]/20 bg-[#FEF2F2] p-5 text-[#7F1D1D]",
        className
      )}
    >
      <div className="flex items-center gap-2.5">
        <AlertCircle className="h-5 w-5 shrink-0 text-[#B91C1C]" aria-hidden="true" />
        <h3 className="text-sm font-semibold">{title}</h3>
      </div>
      <p className="text-sm leading-relaxed text-[#991B1B]">{message}</p>
      {onRetry && (
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={onRetry}
          className="rounded-full border-[#B91C1C]/30 bg-white text-[#7F1D1D] hover:bg-[#FEE2E2] cursor-pointer"
        >
          Try again
        </Button>
      )}
    </div>
  );
}
