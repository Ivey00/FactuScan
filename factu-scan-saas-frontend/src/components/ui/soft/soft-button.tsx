"use client";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function SoftButton({ className, variant = "default", ...props }: React.ComponentProps<typeof Button>) {
  return <Button variant={variant} className={cn(
    "soft-button soft-focus min-h-11 rounded-xl px-4 text-sm font-semibold",
    // The darker accent provides sufficient contrast for white button text.
    variant === "default" && "bg-[var(--brand-button)] text-white hover:bg-[var(--brand-pressed)]",
    className,
  )} {...props} />;
}
