"use client";

import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

export function SoftInput({ className, ...props }: React.ComponentProps<typeof Input>) {
  return <Input className={cn(
    "soft-input soft-focus h-12 rounded-xl border-input bg-card px-4 text-base focus-visible:ring-0",
    className,
  )} {...props} />;
}
