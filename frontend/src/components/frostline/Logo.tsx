import { cn } from "@/lib/utils";

export function Logo({ className, tone = "dark" }: { className?: string; tone?: "dark" | "light" }) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <svg viewBox="0 0 32 32" className="size-8 shrink-0" aria-hidden="true">
        <rect width="32" height="32" rx="8" className="fill-primary" />
        <g className="stroke-frost" strokeWidth="2" strokeLinecap="round" fill="none">
          <path d="M16 6v20M7.3 11l17.4 10M24.7 11 7.3 21" />
          <path d="m13 8 3 3 3-3M13 24l3-3 3 3" />
        </g>
      </svg>
      <span
        className={cn(
          "font-display text-lg font-semibold tracking-tight",
          tone === "light" ? "text-sidebar-accent-foreground" : "text-foreground",
        )}
      >
        Frostline
      </span>
    </span>
  );
}
