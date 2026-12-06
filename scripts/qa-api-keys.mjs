import assert from "node:assert/strict";
import { selectTab } from "./qa-tabs.mjs";

export async function checkApiKeys({ navigate, evaluate, fill, until, command, screenshot }) {
  const context = { evaluate, until };
  const click = label => evaluate(`Array.from(document.querySelectorAll('button')).find(button => button.getClientRects().length && button.innerText === ${JSON.stringify(label)}).click()`);
  await navigate("/team");
  await selectTab(context, "Clés API");
  await selectTab(context, "Nouvelle clé");
  await fill("api-key-name", "Connecteur QA lecture");
  await evaluate("document.querySelector('input[type=checkbox][value=\"usage:read\"]').click()");
  await click("Créer la clé");
  await until(() => evaluate("!!document.getElementById('api-key-secret')"), "one-time key secret");
  assert.equal(await evaluate("document.getElementById('api-key-secret').type"), "password");
  const secret = await evaluate("document.getElementById('api-key-secret').value");
  assert.ok(/^fs_[0-9a-f]{12}_[A-Za-z0-9_-]{43}$/.test(secret), "generated key format");
  const organization = await evaluate("(async () => (await (await fetch('http://localhost:8000/api/v1/auth/me',{credentials:'include'})).json()).organizations[0].id)()");
  // Node requests have no browser cookie: the Bearer key must work on its own.
  const auth = { Authorization: "Bearer " + secret };
  const endpoint = `http://localhost:8000/api/v1/invoices?organization_id=${organization}`;
  assert.equal((await fetch(endpoint, { headers: auth })).status, 200);
  assert.equal((await fetch(`http://localhost:8000/api/v1/usage?organization_id=${organization}`, { headers: auth })).status, 200);
  assert.equal((await fetch(`http://localhost:8000/api/v1/clients?organization_id=${organization}`, { headers: auth })).status, 403);
  assert.equal((await fetch(`http://localhost:8000/api/v1/api-keys?organization_id=${organization}`, { headers: auth })).status, 403);
  // Keep the secret masked in screenshots, and never print/persist it.
  await screenshot("api-key-secret-masked.png");
  await click("J’ai enregistré ma clé");
  await until(() => evaluate("!document.querySelector('[role=dialog]') && document.body.innerText.includes('Connecteur QA lecture')"), "one-time secret closed");
  await click("Actualiser les clés");
  await until(() => evaluate("document.body.innerText.includes('2 requête(s) authentifiée(s)')"), "real key use counter");
  assert.equal(await evaluate(`document.body.innerText.includes(${JSON.stringify(secret)})`), false, "list never reveals key secret");
  await command("Page.reload");
  await selectTab(context, "Clés API");
  await until(() => evaluate("document.body.innerText.includes('Connecteur QA lecture')"), "key metadata persists after reload");
  assert.equal(await evaluate("!!document.getElementById('api-key-secret')"), false, "secret not re-shown after reload");
  await screenshot("api-keys-desktop.png");
  await click("Révoquer la clé");
  await click("Annuler");
  assert.equal((await fetch(endpoint, { headers: auth })).status, 200, "cancel preserves access");
  await click("Révoquer la clé");
  await click("Confirmer la révocation");
  await until(() => evaluate("document.body.innerText.includes('Révoquée') && !document.querySelector('[role=dialog]')"), "revocation persisted");
  assert.equal((await fetch(endpoint, { headers: auth })).status, 401, "revoked key rejected without session fallback");
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  assert.equal(await evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), true);
  await until(() => evaluate("(() => { const tab=Array.from(document.querySelectorAll('[role=tab]')).find(item=>item.textContent==='Clés API'); const item=tab.getBoundingClientRect(); const bounds=tab.parentElement.parentElement.getBoundingClientRect(); return item.left>=bounds.left && item.right<=bounds.right; })()"), "active team tab stays visible on mobile");
  await screenshot("api-keys-mobile.png");
  await selectTab(context, "Utilisation");
  await until(() => evaluate("document.body.innerText.includes('Authorization: Bearer VOTRE_CLE_API')"), "working integration instructions");
  assert.equal(await evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), true);
  console.log("PASS: scoped API key created in UI, masked single-use secret, cookie-free Bearer read/usage, denied scopes/management, real counters, persistence without secret, cancelled/confirmed revocation, desktop/mobile tabs; no email sent");
}
