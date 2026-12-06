import { AppShell } from "@/components/layout/app-shell";

// Protected content waits for the FastAPI session in the browser.
export const instant = false;

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return <AppShell>{children}</AppShell>;
}
