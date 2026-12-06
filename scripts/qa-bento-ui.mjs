// Browser-only visual regression fixtures. No application data or API code is changed.
// Run with the production frontend on localhost:3000: node scripts/qa-bento-ui.mjs
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import assert from "node:assert/strict";

const output = path.resolve(".qa/bento");
mkdirSync(output, { recursive: true });
const browser = spawn(process.env.EDGE_PATH ?? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", [
  "--headless", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--remote-debugging-port=19224",
  `--user-data-dir=${mkdtempSync(path.join(tmpdir(), "factuscan-bento-"))}`, "about:blank",
], { windowsHide: true, stdio: "ignore" });
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
let socket, sequence = 0, empty = false, fail = false;
const pending = new Map(), errors = [], results = [];
const date = "2026-12-06T09:00:00Z";
const user = { id: "ui-user", full_name: "Camille Martin", email: "camille@example.test" };
const organization = { id: "ui-org", name: "Cabinet Martin & Associés", plan: "pro", role: "owner" };
const clients = ["Atelier Lumière", "Studio Horizon", "Maison Rivage"].map((name, i) => ({ id: `client-${i}`, name, organization_id: organization.id, created_at: date }));
const documents = ["validated", "requires_validation", "pending", "read", "failed", "rejected"].map((status, i) => ({
  id: `invoice-${i}`, original_filename: `Facture-${["Atelier-Lumiere", "Studio-Horizon", "Maison-Rivage"][i % 3]}-2026-${i + 1}.pdf`,
  status, page_count: i + 1, created_at: date, updated_at: date, organization_id: organization.id,
  client_folder_id: clients[i % 3].id, mime_type: "application/pdf", processing_error: null, revision: 1,
}));
const values = { supplier: "Atelier Lumière", ice: "001234567890123", invoice_number: "FA-2026-001", invoice_date: "2026-12-06", amount_ht: "1000.00", amount_ttc: "1200.00", currency: "MAD", vat: [] };
const fields = Object.fromEntries(Object.entries(values).map(([key, value]) => [key, key === "vat" ? [] : { value, confidence: 0.98, source: "pdf_text" }]));
const page = items => ({ items, total: items.length, page: 1, page_size: 10 });
function response(url) {
  const p = url.pathname.replace("/api/v1", "");
  if (p === "/auth/me") return { user, organizations: [organization] };
  if (p === "/clients") return empty ? [] : clients;
  if (p === "/usage") return { month: "2026-12", pages: 32, limit: 5000 };
  if (p === "/invoices") return page(empty ? [] : documents.filter(item => (!url.searchParams.get("status") || item.status === url.searchParams.get("status")) && (!url.searchParams.get("search") || item.original_filename.includes(url.searchParams.get("search")))));
  if (p.endsWith("/review")) return { invoice_id: "invoice-0", revision: 1, status: "read", fields: values, confirmed_fields: [], issues: [], approval: null };
  if (p === "/invoices/invoice-0") return { ...documents[0], status: "read", extraction: { version: 1, fields, raw_text: "Facture de démonstration pour inspection visuelle" }, issues: [], attempts: 1, processing: false };
  if (p === "/reviews/queue") return page(empty ? [] : documents.filter(item => ["read", "requires_validation"].includes(item.status)));
  if (p === "/exports/preview") return { eligible_count: 1, excluded_count: 5, can_export: true, plan: "pro", columns: [] };
  if (p.endsWith("/members")) return { members: [{ id: "member-0", user_id: user.id, ...user, role: "owner", joined_at: date }], member_limit: null };
  if (p.endsWith("/delivery")) return { mode: "smtp", local_inbox_url: null };
  return page([]);
}
function command(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => { pending.delete(id); reject(Error(`Timeout: ${method}`)); }, 20000);
    pending.set(id, { resolve, reject, timer });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const result = await command("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
async function until(check, label) {
  for (let i = 0; i < 100; i++) { try { if (await check()) return; } catch {} await pause(200); }
  throw Error(`Timed out: ${label}`);
}
async function navigate(route) {
  await command("Page.navigate", { url: `http://localhost:3000${route}` });
  await until(() => evaluate(`location.pathname === ${JSON.stringify(route.split("?")[0])} && document.readyState === 'complete' && !!document.querySelector('h1, h2')`), route);
  await pause(600);
}
async function screenshot(name) {
  const shot = await command("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
  writeFileSync(path.join(output, name + ".png"), Buffer.from(shot.data, "base64"));
}
async function clickText(selector, text) {
  assert.ok(await evaluate(`(() => { const el = [...document.querySelectorAll(${JSON.stringify(selector)})].find(el => el.textContent.includes(${JSON.stringify(text)}) && el.getClientRects().length); el?.click(); return !!el; })()`), `Control: ${text}`);
  await pause(350);
}
async function layout(route, width, name) {
  await command("Emulation.setDeviceMetricsOverride", { width, height: width < 768 ? 844 : 1000, deviceScaleFactor: 1, mobile: width < 768 });
  await navigate(route);
  const dimensions = await evaluate("({width: innerWidth, content: document.documentElement.scrollWidth})");
  assert.ok(dimensions.content <= dimensions.width, `${route} overflow at ${width}: ${JSON.stringify(dimensions)}`);
  assert.equal(await evaluate("document.body.innerText.includes('Application error:')"), false);
  const unlabeled = await evaluate(`Array.from(document.querySelectorAll('input:not([type=file]), select, textarea')).filter(el => el.getClientRects().length && !el.labels?.length && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby')).map(el => el.id || el.type)`);
  assert.deepEqual(unlabeled, [], `${route}: visible form controls have labels`);
  results.push(`PASS ${route} at ${width}px: no page overflow`);
  if (name) await screenshot(name);
}
try {
  let target;
  await until(async () => { target = (await (await fetch("http://127.0.0.1:19224/json/list")).json()).find(t => t.type === "page"); return target; }, "Edge startup");
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.addEventListener("open", resolve); socket.addEventListener("error", reject); });
  socket.addEventListener("message", async ({ data }) => {
    const message = JSON.parse(data), callback = pending.get(message.id);
    if (callback) { pending.delete(message.id); clearTimeout(callback.timer); if (message.error) callback.reject(Error(message.error.message)); else callback.resolve(message.result); }
    if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails.exception?.description ?? message.params.exceptionDetails.text);
    if (message.method === "Fetch.requestPaused") {
      const { requestId, request } = message.params, url = new URL(request.url);
      if (url.pathname.endsWith("/file")) {
        await command("Fetch.fulfillRequest", { requestId, responseCode: 200, responseHeaders: [{ name: "Content-Type", value: "application/pdf" }, { name: "Access-Control-Allow-Origin", value: "http://localhost:3000" }, { name: "Access-Control-Allow-Credentials", value: "true" }], body: readFileSync("datasets/demo/facture-demo.pdf").toString("base64") });
        return;
      }
      const failure = fail && url.pathname.endsWith("/invoices");
      const body = failure ? { error: { code: "ui_fixture_error", message: "Erreur de chargement des documents." } } : response(url);
      await command("Fetch.fulfillRequest", { requestId, responseCode: failure ? 500 : 200, responseHeaders: [
        { name: "Content-Type", value: "application/json" }, { name: "Access-Control-Allow-Origin", value: "http://localhost:3000" }, { name: "Access-Control-Allow-Credentials", value: "true" },
      ], body: Buffer.from(JSON.stringify(body)).toString("base64") });
    }
  });
  await command("Page.enable"); await command("Runtime.enable");
  await command("Fetch.enable", { patterns: [{ urlPattern: "*/api/v1/*" }] });
  for (const width of [1440, 1024, 768, 390, 320]) {
    for (const route of ["/login", "/register", "/accept-invite", "/dashboard", "/invoices", "/clients", "/review", "/exports", "/team", "/received-invites", "/invoices/invoice-0"]) {
      await layout(route, width, [1440, 390].includes(width) ? `${route.replaceAll("/", "-").slice(1)}-${width}` : undefined);
    }
    console.log(`PASS all routes at ${width}px`);
  }
  await layout("/invoices?tab=upload", 390, "upload-390");
  assert.ok(await evaluate("!!document.querySelector('input[type=file]')"), "Upload remains available");
  await layout("/dashboard", 390);
  await evaluate("document.querySelector('[aria-label=\"Ouvrir le menu\"]').click()");
  await until(() => evaluate("!!document.querySelector('[role=dialog] a[aria-current=page]')"), "mobile navigation");
  await screenshot("mobile-navigation");
  await command("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  await until(() => evaluate("!document.querySelector('[role=dialog]')"), "Escape closes navigation");
  results.push("PASS mobile navigation opens, highlights route, closes with Escape");
  await evaluate("document.querySelector('[aria-label=\"Menu du compte\"]').click()");
  await until(() => evaluate("!!document.querySelector('[role=menuitem]')"), "account menu");
  assert.ok(await evaluate("document.querySelector('[role=menu]').innerText.includes('Se déconnecter')"));
  results.push("PASS account menu retains logout action");
  await layout("/clients", 1440);
  await evaluate("(() => {const input=document.getElementById('folder-search');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,'no-match');input.dispatchEvent(new Event('input',{bubbles:true}));})()");
  await until(() => evaluate("document.body.innerText.includes('Aucun dossier ne correspond')"), "folder search");
  results.push("PASS folder search and no-results state");
  await layout("/dashboard", 1440);
  await evaluate("document.querySelector('[aria-label=\"Personnaliser l’apparence\"]').click()");
  await until(() => evaluate("!!document.querySelector('[role=dialog]')"), "appearance dialog");
  await clickText('button', 'Sombre');
  await clickText('button', 'Terminer');
  await screenshot("dashboard-dark-1440");
  assert.ok(await evaluate("document.documentElement.classList.contains('dark')"));
  results.push("PASS dark theme switch");
  const contrast = await evaluate(`(() => {
    function luminance(hex) { let value=hex.trim().slice(1); if(value.length===3)value=value.split('').map(v=>v+v).join(''); const rgb = value.match(/.{2}/g).map(v => parseInt(v, 16) / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722; }
    function ratio(a,b) { const x=luminance(a),y=luminance(b); return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05); }
    const root=document.documentElement, ratios=[];
    for (const dark of [false,true]) { root.classList.toggle('dark',dark); for (const accent of ['blue','pink','green','sky','gold','violet']) { root.dataset.accent=accent; const css=getComputedStyle(root),v=key=>css.getPropertyValue(key).trim(); for (const token of ['--text','--muted-text','--brand-hover','--success','--warning','--error']) { ratios.push({dark,accent,token,ratio:ratio(v(token),v('--surface'))}); } ratios.push({dark,accent,token:'button',ratio:ratio('#ffffff',v('--brand-button'))}); }}
    root.classList.add('dark');root.dataset.accent='blue';return ratios;
  })()`);
  assert.deepEqual(contrast.filter(item => item.ratio < 4.5), [], "Semantic text and button colors meet 4.5:1 on card surfaces");
  results.push("PASS semantic text and primary button contrast, all 12 appearance combinations (4.5:1 minimum)");
  await command("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
  assert.ok(await evaluate("parseFloat(getComputedStyle(document.querySelector('.soft-button')).transitionDuration) < 0.01"));
  results.push("PASS reduced-motion styles");
  await command("Emulation.setEmulatedMedia", { features: [] });
  await evaluate("localStorage.clear()");
  await layout("/dashboard", 390);
  await evaluate("document.querySelector('[aria-label=\"Ouvrir le menu\"]').click()");
  await until(() => evaluate("!!document.querySelector('[role=dialog]')"), "mobile plan navigation");
  await clickText('button', 'Voir les offres');
  await until(() => evaluate("[...document.querySelectorAll('[role=dialog]')].some(dialog => dialog.textContent.includes('Choisir votre plan'))"), "plans dialog");
  assert.ok(await evaluate("document.documentElement.scrollWidth <= innerWidth"));
  await screenshot("plans-390");
  results.push("PASS mobile plans dialog");
  await layout("/team", 1440);
  await clickText('[role=tab]', 'Clés API');
  await screenshot("api-keys-1440");
  await clickText('[role=tab]', 'Invitations');
  await screenshot("team-invitations-1440");
  results.push("PASS team management and API key tabs");
  empty = true;
  await layout("/invoices", 390, "invoices-empty-390");
  assert.ok(await evaluate("document.body.innerText.includes('Aucune facture pour le moment')"));
  empty = false; fail = true;
  await layout("/invoices", 390, "invoices-error-390");
  await until(() => evaluate("document.body.innerText.includes('Erreur de chargement des documents.')"), "error state");
  results.push("PASS empty and API error states");
  assert.deepEqual(errors, [], "No uncaught browser exceptions");
  writeFileSync(path.join(output, "results.json"), JSON.stringify({ mode: "browser-only API fixtures; no backend mutations", results, errors }, null, 2));
  console.log(results.join("\n"));
} catch (error) {
  writeFileSync(path.join(output, "results.json"), JSON.stringify({ mode: "browser-only API fixtures; no backend mutations", results, errors, failure: String(error) }, null, 2));
  await screenshot("failure").catch(() => {});
  console.error(await evaluate("document.body.innerText").catch(() => "No browser content"));
  throw error;
} finally {
  if (socket?.readyState === WebSocket.OPEN) { await command("Browser.close").catch(() => {}); socket.close(); }
  browser.kill();
}
