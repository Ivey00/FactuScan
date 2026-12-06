"use client";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { cn } from "@/lib/utils";
import { useEffect, useRef } from "react";

export function SoftTabs({ className, orientation = "horizontal", ...props }: Omit<React.ComponentProps<typeof Tabs>, "className"> & { className?: string }) {
  return <Tabs {...props} orientation={orientation} className={cn("min-w-0 gap-4", orientation === "horizontal" ? "flex-col" : "flex-row", className)} />;
}

export function SoftTabsList({ className, ...props }: Omit<React.ComponentProps<typeof TabsList>, "className"> & { className?: string }) {
  const container = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const element = container.current;
    if (!element) return;
    const reveal = () => {
      const active = element.querySelector<HTMLElement>('[role="tab"][aria-selected="true"]');
      if (!active || !element.clientWidth) return;
      const item = active.getBoundingClientRect(), bounds = element.getBoundingClientRect();
      element.scrollTo({ left: element.scrollLeft + item.left - bounds.left - (element.clientWidth - item.width) / 2, behavior: "auto" });
    };
    const resize = new ResizeObserver(reveal);
    const selection = new MutationObserver(reveal);
    resize.observe(element);
    selection.observe(element, { subtree: true, attributes: true, attributeFilter: ["aria-selected"] });
    reveal();
    return () => { resize.disconnect(); selection.disconnect(); };
  }, []);
  return <div ref={container} className="min-w-0 max-w-full overflow-x-auto px-1 py-2"><TabsList {...props} className={cn("soft-tabs-list h-auto min-h-12 w-max gap-1 rounded-2xl p-1", className)} /></div>;
}

export function SoftTabsTrigger({ className, ...props }: Omit<React.ComponentProps<typeof TabsTrigger>, "className"> & { className?: string }) {
  return <TabsTrigger {...props} className={cn("soft-tab soft-focus h-auto min-h-11 flex-none rounded-xl px-4 py-2 text-sm font-semibold", className)} />;
}

export function SoftTabsContent({ className, ...props }: Omit<React.ComponentProps<typeof TabsContent>, "className"> & { className?: string }) {
  return <TabsContent {...props} className={cn("min-w-0 data-[hidden]:hidden [&[hidden]]:hidden", className)} />;
}
