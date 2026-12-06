"use client";

import { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { useAppearance } from "./use-appearance";
import { MotionConfig } from "motion/react";

export function Providers({ children }: { children: React.ReactNode }) {
  const { mode } = useAppearance();
  const [client] = useState(() => new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 30_000 } },
  }));
  return <QueryClientProvider client={client}><MotionConfig reducedMotion="user">{children}<Toaster theme={mode} position="top-right" richColors /></MotionConfig></QueryClientProvider>;
}
