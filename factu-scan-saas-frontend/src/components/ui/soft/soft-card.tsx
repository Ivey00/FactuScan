import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

export function SoftCard({ className, ...props }: ComponentProps<"section">) {
  return <section className={cn("soft-card p-5 sm:p-6", className)} {...props} />;
}
