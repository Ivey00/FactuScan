import { ReceivedInvitations } from "@/features/team/components/received-invitations";

export const instant = false;

export default function ReceivedInvitesPage() {
  return <><h1 className="font-heading mb-6 text-3xl font-bold">Vos invitations</h1><ReceivedInvitations /></>;
}
