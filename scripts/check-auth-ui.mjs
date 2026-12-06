// Dependency-free browser smoke check using an isolated Edge profile and CDP.
// Requires Node 24, Microsoft Edge, and both application servers running.
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { checkClientManagement, checkReprocessingAndProtectedDeletion } from "./qa-invoice-regressions.mjs";
import { checkCalculatedTtc } from "./qa-image-recovery.mjs";
import { checkReviewWorkflow } from "./qa-review-workflow.mjs";
import { checkModelConfidence } from "./qa-ml-workflow.mjs";
import { checkAmountReconciliation } from "./qa-amount-reconciliation.mjs";
import { checkNoiseAndDuplicateResolution } from "./qa-noise-validation.mjs";
import { selectTab } from "./qa-tabs.mjs";
import { checkLayoutAndLifecycle } from "./qa-layout-lifecycle.mjs";
import { checkTeamWorkflow } from "./qa-team-workflow.mjs";
import { checkReceivedInvitations } from "./qa-received-invitations.mjs";
import { checkApiKeys } from "./qa-api-keys.mjs";
import { checkPlans } from "./qa-plans.mjs";
import { checkThemes } from "./qa-themes.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const edgePath = process.env.EDGE_PATH ?? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const profile = mkdtempSync(path.join(tmpdir(), "factuscan-browser-"));
const email = `ui-${randomUUID()}@example.com`;
const password = randomUUID();
const debugPort = 19222;
const appearanceOnly = process.argv.includes("--appearance-only");
const invoiceRegressions = process.argv.includes("--invoice-regressions");
const imageRecovery = process.argv.includes("--image-recovery");
const reviewFlow = process.argv.includes("--review-flow");
const reconciliationFlow = process.argv.includes("--reconciliation-flow");
const noiseValidationFlow = process.argv.includes("--noise-validation-flow");
const layoutFlow = process.argv.includes("--layout-flow");
const teamFlow = process.argv.includes("--team-flow");
const receivedFlow = process.argv.includes("--received-flow");
const apiKeysFlow = process.argv.includes("--api-keys-flow");
const plansFlow = process.argv.includes("--plans-flow");
const themesFlow = process.argv.includes("--themes-flow");
const dockerMode = process.argv.includes("--docker");
const extraAccounts = [];
const mlFlow = process.argv.includes("--ml-flow") || reconciliationFlow || noiseValidationFlow;
const invoiceFlow = process.argv.includes("--invoice-flow") || invoiceRegressions || imageRecovery || reviewFlow || mlFlow || layoutFlow;
const browser = spawn(edgePath, ["--headless", "--disable-gpu", "--no-first-run",
  "--no-default-browser-check", `--remote-debugging-port=${debugPort}`,
  `--user-data-dir=${profile}`, "about:blank"], { windowsHide: true, stdio: "ignore" });
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let socket;
let nextId = 0;
const pending = new Map();

async function until(check, label, timeout = 20000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    try { if (await check()) return; } catch { /* Target may still be navigating. */ }
    await pause(150);
  }
  throw new Error(`Timed out: ${label}`);
}

function command(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++nextId;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`CDP timeout: ${method}`)); }, 15000);
    pending.set(id, { resolve, reject, timer });
    socket.send(JSON.stringify({ id, method, params }));
  });
}

async function evaluate(expression) {
  const result = await command("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (result.exceptionDetails) throw new Error("Browser evaluation failed");
  return result.result.value;
}

async function fill(id, value) {
  await evaluate(`(() => {
    const input = document.getElementById(${JSON.stringify(id)});
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(input, ${JSON.stringify(value)});
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
  })()`);
}

async function navigate(route) {
  await command("Page.navigate", { url: `http://localhost:3000${route}` });
  await until(() => evaluate(`document.readyState === 'complete' && location.pathname === ${JSON.stringify(new URL(route, "http://localhost:3000").pathname)}`), route);
}

async function screenshot(name) {
  const directory = path.join(root, ".qa");
  mkdirSync(directory, { recursive: true });
  const result = await command("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
  writeFileSync(path.join(directory, name), Buffer.from(result.data, "base64"));
}

async function checkInputAppearance() {
  const response = await fetch("http://localhost:3000/", { redirect: "manual" });
  assert.equal(response.status, 307, "entry URL must redirect before rendering");
  assert.equal(new URL(response.headers.get("location"), response.url).pathname, "/dashboard");
  await command("DOM.enable");
  await command("CSS.enable");
  // A dark OS preference must not make this light design's inputs unreadable.
  await command("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "dark" }] });
  for (const route of ["/login", "/register"]) {
    await navigate(route);
    await until(() => evaluate("!!document.getElementById('email')"), "input rendering");
    await pause(500);
    const { root: document } = await command("DOM.getDocument");
    for (const id of ["email", "password"]) {
      await fill(id, id === "email" ? "readable@example.com" : "Readable-password-123");
      const { nodeId } = await command("DOM.querySelector", { nodeId: document.nodeId, selector: `#${id}` });
      const textStyle = () => evaluate(`(() => {
        const input = document.getElementById(${JSON.stringify(id)});
        const style = getComputedStyle(input);
        return { color: style.color, fill: style.webkitTextFillColor,
          caret: style.caretColor, autofill: input.matches(':autofill') };
      })()`);
      assert.equal((await textStyle()).fill, "rgb(17, 24, 39)", `${route}: normal ${id} text`);
      await command("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: ["autofill"] });
      const autofilled = await textStyle();
      assert.equal(autofilled.autofill, true, "browser autofill style must be active");
      assert.equal(autofilled.fill, "rgb(17, 24, 39)", `${route}: autofilled ${id} text`);
      await evaluate(`document.getElementById(${JSON.stringify(id)}).focus()`);
      assert.equal((await textStyle()).caret, "rgb(17, 24, 39)", `${route}: autofilled ${id} caret`);
    }
    await screenshot(route === "/login" ? "login-autofill.png" : "register-autofill.png");
  }
  // Exercise navigation to the entry URL as well as its HTTP response.
  await command("Page.navigate", { url: "http://localhost:3000/" });
  await until(() => evaluate("['/dashboard', '/login'].includes(location.pathname)"), "entry navigation");
  console.log("PASS: root redirect, readable normal/focused/autofilled inputs with dark OS preference");
}

async function checkInvoiceFlow() {
  await navigate("/clients");
  await selectTab({ evaluate, until }, "Nouveau dossier");
  await until(() => evaluate("!!document.getElementById('client-name')"), "client form");
  await pause(500);
  await fill("client-name", "Client test OCR");
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate("document.body.innerText.includes('Client test OCR')"), "persisted client folder");
  if (invoiceRegressions) await checkClientManagement({ root, email, evaluate, until, fill, command });
  await navigate("/invoices");
  await selectTab({ evaluate, until }, "Déposer");
  await until(() => evaluate("!!document.querySelector('input[type=file]')"), "upload form");
  await pause(500);
  const { root: document } = await command("DOM.getDocument");
  const { nodeId } = await command("DOM.querySelector", { nodeId: document.nodeId, selector: "input[type=file]" });
  const filename = imageRecovery ? "Facture PixelTech Solutions aux accents violets.png" : invoiceRegressions ? "facture-img.pdf" : reviewFlow ? "facture-incoherente.pdf" : "facture-demo.pdf";
  const invoiceFile = imageRecovery ? `datasets/generated/${filename}` : invoiceRegressions ? "datasets/generated/facture-img.pdf" : `datasets/demo/${filename}`;
  await command("DOM.setFileInputFiles", { nodeId, files: [path.join(root, invoiceFile)] });
  await until(() => evaluate("!document.querySelector('button[type=submit]').disabled"), "selected PDF");
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate(`!!Array.from(document.querySelectorAll('a')).find(a => a.innerText === ${JSON.stringify(filename)})`), "stored invoice in list");
  await evaluate(`Array.from(document.querySelectorAll('a')).find(a => a.innerText === ${JSON.stringify(filename)}).click()`);
  await until(() => evaluate("!!document.getElementById('review-ice')"), "Celery OCR results", 120000);
  await selectTab({ evaluate, until }, "Champs extraits");
  const text = await evaluate("document.body.innerText");
  const ice = imageRecovery ? "002589741000056" : invoiceRegressions ? "003456789000027" : "001234567890123";
  assert.ok(text.includes(ice), "ICE extracted by real worker");
  assert.match(text, imageRecovery ? /11\s500,00/ : invoiceRegressions ? /13\s400,00/ : /1\s000,00/, "HT extracted by real worker, formatted in French");
  assert.match(text, imageRecovery ? /13\s800,00/ : invoiceRegressions ? /16\s080,00/ : reviewFlow ? /1\s300,00/ : /1\s200,00/, "TTC extracted by real worker, formatted in French");
  if (imageRecovery) {
    assert.ok(text.includes("PIXELTECH SOLUTIONS S.A.R.L."), "correct supplier separated from customer");
    assert.ok(text.includes("Extrait par OCR"), "damaged but directly read TTC is not labelled calculated");
  }
  if (invoiceRegressions) {
    assert.ok(text.includes("NS-2026-0148") && !text.includes("N NOVA STUDIO"), "supplier and exact number fixed");
    assert.ok(text.includes("Extrait du PDF"), "field provenance displayed");
    await checkReprocessingAndProtectedDeletion({ evaluate, until, navigate });
  }
  await selectTab({ evaluate, until }, "Vérification");
  if (!imageRecovery) await until(() => evaluate(`(() => {
    const canvas = document.querySelector('.react-pdf__Page__canvas');
    if (!canvas || canvas.width < 100) return false;
    const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
    return data.some((value, index) => index % 4 === 3 && value > 0 && data[index - 3] < 180);
  })()`), "PDF preview with visible document content");
  else await until(() => evaluate("!!Array.from(document.querySelectorAll('img')).find(img => img.alt === 'Facture originale' && img.complete && img.naturalWidth > 100)"), "authenticated original image preview");
  await screenshot("invoice-detail-desktop.png");
  await command("Page.reload");
  await until(() => evaluate(`document.getElementById('review-ice')?.value === ${JSON.stringify(ice)}`), "saved extraction after reload");
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await pause(500);
  assert.equal(await evaluate("document.documentElement.scrollWidth <= window.innerWidth"), true, "invoice mobile overflow");
  await screenshot("invoice-detail-mobile.png");
  await evaluate("document.querySelector('button[aria-label=\"Ouvrir le menu\"]').click()");
  await until(() => evaluate("!!document.querySelector('[role=dialog]')"), "mobile navigation drawer");
  await command("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape" });
  await command("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape" });
  await until(() => evaluate("!document.querySelector('[role=dialog]')"), "keyboard-close mobile drawer");
  console.log("PASS: client folder, PDF upload, real Celery OCR, saved fields, mobile detail and keyboard navigation");
  if (imageRecovery) {
    await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
    await checkCalculatedTtc({ root, navigate, evaluate, until, pause, command, screenshot });
  }
  if (reviewFlow) {
    await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
    await checkReviewWorkflow({ root, email, navigate, evaluate, fill, until, pause, command, screenshot });
  }
  if (mlFlow) await checkModelConfidence({ evaluate, until, screenshot });
  if (reconciliationFlow) await checkAmountReconciliation({ root, navigate, evaluate, until, pause, command, screenshot });
  if (noiseValidationFlow) await checkNoiseAndDuplicateResolution({ root, navigate, evaluate, fill, until, pause, command, screenshot });
  if (layoutFlow) await checkLayoutAndLifecycle({ root, email, navigate, evaluate, fill, until, pause, command, screenshot });
}

try {
  let target;
  await until(async () => {
    const targets = await (await fetch(`http://127.0.0.1:${debugPort}/json/list`)).json();
    target = targets.find((item) => item.type === "page");
    return !!target;
  }, "Edge startup");
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.addEventListener("open", resolve); socket.addEventListener("error", reject); });
  socket.addEventListener("message", ({ data }) => {
    const result = JSON.parse(data);
    const callback = pending.get(result.id);
    if (!callback) return;
    pending.delete(result.id);
    clearTimeout(callback.timer);
    if (result.error) callback.reject(new Error(result.error.message));
    else callback.resolve(result.result);
  });
  await command("Page.enable");
  await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await checkInputAppearance();
  if (!appearanceOnly) {
  await navigate("/register");
  await until(() => evaluate("!!document.querySelector('button[type=submit]')"), "registration form");
  // Wait for hydration before dispatching input events.
  await pause(1000);
  await screenshot("auth-desktop.png");
  await fill("full_name", "Test Interface");
  await fill("organization_name", "Cabinet de test UI");
  await fill("email", email);
  await fill("password", password);
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate("location.pathname === '/dashboard' && document.body.innerText.includes('Test Interface')"), "registration and account page");
  await command("Page.reload");
  await until(() => evaluate("document.body.innerText.includes('Cabinet de test UI')"), "persisted session after reload");
  console.log("PASS: browser registration, saved organization, session after reload");
  await evaluate("document.querySelector('[aria-label=\"Menu du compte\"]').click()");
  await until(() => evaluate("!!document.querySelector('[role=menuitem]')"), "account menu");
  await evaluate("Array.from(document.querySelectorAll('button, [role=menuitem]')).find(b => b.innerText.includes('Se déconnecter')).click()");
  await until(() => evaluate("location.pathname === '/login'"), "logout");
  await pause(500);
  await fill("email", email);
  await fill("password", "wrong-password");
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate("document.querySelector('[role=alert]')?.innerText.includes('incorrect')"), "invalid credentials error");
  await fill("password", password);
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate("location.pathname === '/dashboard' && document.body.innerText.includes('Test Interface')"), "login");
  console.log("PASS: logout, incorrect password feedback, login");
  if (invoiceFlow) await checkInvoiceFlow();
  if (teamFlow) await checkTeamWorkflow({ root, email, password, extraAccounts, navigate, evaluate, fill, until, pause, command, screenshot });
  if (receivedFlow) await checkReceivedInvitations({ root, email, extraAccounts, navigate, evaluate, fill, until, command, screenshot });
  if (apiKeysFlow) await checkApiKeys({ navigate, evaluate, fill, until, command, screenshot });
  if (plansFlow) await checkPlans({ root, email, dockerMode, navigate, evaluate, fill, until, command, screenshot });
  if (themesFlow) await checkThemes({ navigate, evaluate, until, command, screenshot });
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await navigate("/register");
  await until(() => evaluate("!!document.getElementById('organization_name')"), "mobile form");
  assert.equal(await evaluate("document.documentElement.scrollWidth <= window.innerWidth"), true, "mobile horizontal overflow");
  const material = await evaluate("getComputedStyle(document.querySelector('.soft-card')).backgroundColor");
  assert.equal(material, "rgb(255, 255, 255)");
  await screenshot("auth-mobile.png");
  console.log("PASS: 390px mobile layout, specified surface color");
  }
} catch (error) {
  await screenshot("ui-failure.png").catch(() => {});
  console.error(await evaluate("JSON.stringify({path: location.pathname, focus: document.activeElement?.tagName, viewport: innerWidth, client: document.documentElement.clientWidth, tabs: Array.from(document.querySelectorAll('[role=tab]')).map(tab => ({text: tab.textContent, selected: tab.getAttribute('aria-selected'), visible: !!tab.getClientRects().length}))})").catch(() => "Browser diagnostics unavailable"));
  throw error;
} finally {
  if (socket?.readyState === WebSocket.OPEN) {
    await command("Browser.close").catch(() => {});
    socket.close();
  }
  if (!browser.killed) browser.kill();
  // Remove only this run's generated account; never touch manual test accounts.
  if (!appearanceOnly) {
  for (const accountEmail of [email, ...extraAccounts]) {
  const cleanup = spawnSync(dockerMode ? "docker" : path.join(root, "factu-scan-saas-backend/.venv/Scripts/python.exe"),
    dockerMode ? ["compose", "-f", path.join(root, "compose.yaml"), "exec", "-T", "backend", "python", "-m", "scripts.cleanup_ui_account"] : ["-m", "scripts.cleanup_ui_account"], {
      cwd: path.join(root, "factu-scan-saas-backend"), input: accountEmail, encoding: "utf8", windowsHide: true,
    });
  if (cleanup.status !== 0) throw new Error(`Test account cleanup failed: ${cleanup.stderr}`);
  }
  }
}
