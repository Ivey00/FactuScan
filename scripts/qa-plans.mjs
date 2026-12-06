import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { selectTab } from "./qa-tabs.mjs";

export async function checkPlans({ root, email, dockerMode, navigate, evaluate, fill, until, command, screenshot }) {
  const context = { evaluate, until };
  const click = label => evaluate(`Array.from(document.querySelectorAll('button')).find(b => b.getClientRects().length && b.innerText === ${JSON.stringify(label)}).click()`);
  const dialog = async () => {
    await until(() => evaluate("document.querySelector('[role=dialog]')?.innerText.includes('Choisir votre plan')"), "plans panel");
    await new Promise(resolve => setTimeout(resolve, 250));
  };
  const close = async () => { await click("Fermer"); await until(() => evaluate("!document.querySelector('[role=dialog]')"), "panel dismissed"); };
  const request = (route) => evaluate(`(async () => { const r = await fetch('http://localhost:8000/api/v1/' + ${JSON.stringify(route)}, {credentials:'include'}); if (!r.ok) throw new Error('API ' + r.status); return r.json(); })()`);
  const organization = (await request("auth/me")).organizations[0].id;
  const query = `?organization_id=${organization}`;

  await navigate("/exports");
  await until(() => evaluate("!!Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Télécharger Excel'))"), "export controls");
  await click("Télécharger Excel (.xlsx)");
  await dialog();
  assert.equal(await evaluate("document.querySelector('[role=dialog]').innerText.includes('sans carte bancaire')"), true);
  await screenshot("plans-desktop.png");
  await close();
  assert.equal((await request("auth/me")).organizations[0].plan, "free", "closing leaves the Free plan unchanged");

  await navigate("/team");
  await selectTab(context, "Invitations");
  await click("Débloquer les invitations");
  await dialog();
  await close();

  await navigate("/clients");
  await selectTab(context, "Nouveau dossier");
  await fill("client-name", "Premier client plans");
  await click("Créer le dossier");
  await until(() => evaluate("document.body.innerText.includes('Premier client plans')"), "first Free folder");

  // Reserve the Free quota only for this uniquely generated QA tenant.
  assert.match(email, /^ui-[0-9a-f-]{36}@example\.com$/);
  const code = `from uuid import UUID
from app.db.session import SessionFactory
from app.modules.organizations.models import Organization
from app.modules.users.models import User
from app.modules.subscriptions.service import UsageService
with SessionFactory.begin() as db:
    organization = db.get(Organization, UUID('${organization}'))
    assert db.get(User, organization.owner_id).email == '${email}'
    UsageService(db).reserve(organization.id, 50)
`;
  const seeded = spawnSync(dockerMode ? "docker" : path.join(root, "factu-scan-saas-backend/.venv/Scripts/python.exe"),
    dockerMode ? ["compose", "-f", path.join(root, "compose.yaml"), "exec", "-T", "backend", "python", "-c", code] : ["-c", code],
    { cwd: path.join(root, "factu-scan-saas-backend"), encoding: "utf8", windowsHide: true });
  assert.equal(seeded.status, 0, seeded.stderr);

  await navigate("/invoices?tab=upload");
  await until(() => evaluate("!!document.querySelector('input[type=file]')"), "invoice upload");
  await evaluate(`(async () => {
    const canvas = document.createElement('canvas'); canvas.width = 1200; canvas.height = 1600;
    const drawing = canvas.getContext('2d'); drawing.fillStyle = 'white'; drawing.fillRect(0,0,1200,1600);
    drawing.fillStyle = 'black'; drawing.font = '40px sans-serif'; drawing.fillText('FACTURE FICTIVE',80,150);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
    const transfer = new DataTransfer(); transfer.items.add(new File([blob], 'plans-quota.png', {type:'image/png'}));
    const input = document.querySelector('input[type=file]'); input.files = transfer.files;
    input.dispatchEvent(new Event('change', {bubbles:true}));
  })()`);
  await until(() => evaluate("!document.querySelector('button[type=submit]').disabled"), "test image selected");
  await evaluate("document.querySelector('button[type=submit]').click()");
  await dialog();
  await close();
  assert.equal((await request("usage" + query)).pages, 50, "quota rejection never charges pages");

  await navigate("/clients");
  await selectTab(context, "Nouveau dossier");
  await fill("client-name", "Deuxième client plans");
  await click("Créer le dossier");
  await dialog();
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  assert.equal(await evaluate("document.querySelector('[role=dialog]').scrollWidth <= document.querySelector('[role=dialog]').clientWidth"), true, "plans panel fits a mobile viewport");
  await screenshot("plans-mobile.png");
  await click("Choisir Pro");
  await until(() => evaluate("!document.querySelector('[role=dialog]') && document.body.innerText.includes('plusieurs dossiers')"), "Pro activated without navigation");
  assert.equal(await evaluate("document.getElementById('client-name').value"), "Deuxième client plans", "folder form is preserved");
  await click("Créer le dossier");
  await until(() => evaluate("document.body.innerText.includes('Deuxième client plans')"), "previously blocked action succeeds");
  assert.equal((await request("usage" + query)).limit, 2000);
  assert.equal((await request("usage" + query)).pages, 50);
  assert.equal((await request("exports/preview" + query)).can_export, true);
  await command("Page.reload");
  await until(async () => (await request("auth/me")).organizations[0].plan === "pro", "Pro persists after reload");
  await navigate("/team");
  await selectTab(context, "Invitations");
  assert.equal(await evaluate("document.getElementById('invite-email').disabled"), false);
  await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  console.log("PASS: all four plan gates, dismiss, no-payment activation, preserved form, immediate quota/export/team refresh, persistence and mobile plans panel");
}
