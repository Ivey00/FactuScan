import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { selectTab } from "./qa-tabs.mjs";

// Incoming-notification check uses a guarded DB fixture, never an external email.
export async function checkReceivedInvitations({ root, email, extraAccounts, navigate, evaluate, fill, until, command, screenshot }) {
  const context = { evaluate, until };
  const click = async label => {
    if (label === "Se déconnecter") {
      await evaluate("document.querySelector('[aria-label=\"Menu du compte\"]').click()");
      await until(() => evaluate("!!document.querySelector('[role=menuitem]')"), "account menu");
    }
    return evaluate(`Array.from(document.querySelectorAll('button, [role=menuitem]')).find(button => button.getClientRects().length && (button.innerText === ${JSON.stringify(label)} || button.getAttribute('aria-label') === ${JSON.stringify(label)})).click()`);
  };
  await navigate("/team");
  await selectTab(context, "Invitations");
  const delivery = await evaluate("(async () => { const me=await (await fetch('http://localhost:8000/api/v1/auth/me',{credentials:'include'})).json(); return (await fetch('http://localhost:8000/api/v1/organizations/'+me.organizations[0].id+'/invitations/delivery',{credentials:'include'})).json(); })()");
  await until(() => evaluate(delivery.mode === "local" ? "document.body.innerText.includes('Boîte de test locale active') && document.body.innerText.includes('Gmail')" : "document.body.innerText.includes('serveur e-mail configuré')"), "delivery destination explained");
  assert.equal(await evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), true, "navbar fits desktop with invitation bell");
  await screenshot("invitation-delivery-status.png");
  await click("Se déconnecter");
  await until(() => evaluate("location.pathname === '/login'"), "owner logged out");
  const recipient = `ui-${randomUUID()}@example.com`;
  extraAccounts.push(recipient);
  await navigate("/register");
  await until(() => evaluate("!!document.getElementById('organization_name')"), "recipient registration form");
  await fill("full_name", "Destinataire Gratuit");
  await fill("organization_name", "Cabinet personnel du destinataire");
  await fill("email", recipient);
  await fill("password", randomUUID());
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate("location.pathname === '/dashboard' && document.body.innerText.includes('Plan Gratuit')"), "recipient has own Free account");
  const fixture = spawnSync(path.join(root, "factu-scan-saas-backend/.venv/Scripts/python.exe"), ["-m", "scripts.seed_ui_invitation"], {
    cwd: path.join(root, "factu-scan-saas-backend"), encoding: "utf8", input: JSON.stringify({ owner: email, recipient }), windowsHide: true,
  });
  assert.equal(fixture.status, 0, fixture.stderr);
  const expected = JSON.parse(fixture.stdout);
  await until(() => evaluate("!!document.querySelector('a[aria-label=\"Invitations reçues : 1\"]')"), "notification appears after polling", 35000);
  await screenshot("invitation-notification-bell.png");
  await navigate("/team");
  await selectTab(context, "Invitations reçues");
  await until(() => evaluate("document.body.innerText.includes('Cabinet de test UI') && document.body.innerText.includes('Rejoindre')"), "Free recipient sees incoming invitation");
  await evaluate("document.querySelector('a[href=\"/received-invites\"]').click()");
  await until(() => evaluate("location.pathname === '/received-invites' && document.body.innerText.includes('Rejoindre')"), "bell opens personal invitation page");
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  assert.equal(await evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), true, "notification page fits mobile");
  await screenshot("received-invitation-mobile.png");
  await click("Rejoindre");
  await until(() => evaluate("!!document.getElementById('received-invitation-link')"), "email confirmation required");
  await fill("received-invitation-link", expected.invitation_link);
  await click("Confirmer l’invitation");
  await until(() => evaluate("location.pathname === '/team' && document.body.innerText.includes('Plan Pro') && document.body.innerText.includes('Destinataire Gratuit')"), "Free recipient joins Pro workspace");
  const joined = await evaluate("(async () => { const me=await (await fetch('http://localhost:8000/api/v1/auth/me',{credentials:'include'})).json(); const received=await (await fetch('http://localhost:8000/api/v1/invitations/received',{credentials:'include'})).json(); return {orgs:me.organizations, selected:sessionStorage.getItem('factuscan-active-organization'), pending:received.total}; })()");
  assert.equal(joined.orgs.length, 2);
  assert.ok(joined.orgs.some(org => org.plan === "free" && org.name === "Cabinet personnel du destinataire"));
  assert.equal(joined.selected, expected.organization_id);
  assert.equal(joined.pending, 0);
  await command("Page.reload");
  await until(() => evaluate("document.body.innerText.includes('Plan Pro') && document.body.innerText.includes('Destinataire Gratuit')"), "joined organization persists after reload");
  console.log("PASS: truthful local/SMTP delivery banner, notification polling, Free account incoming invitations, desktop/mobile bell and received page, confirmed email-link join, retained personal Free organization and persistent Pro selection; no email sent");
}
