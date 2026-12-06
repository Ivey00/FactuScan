import { AuthLayout } from "@/features/auth/components/auth-layout";
import { AcceptInvitation } from "@/features/team/components/accept-invitation";

export const instant = false;

export default function AcceptInvitePage() {
  return <AuthLayout><AcceptInvitation /></AuthLayout>;
}
