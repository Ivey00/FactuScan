import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { selectTab } from "./qa-tabs.mjs";

export async function checkAmountReconciliation({ root, navigate, evaluate, until, pause, command, screenshot }) {
  const filename = "FS-000002-rotation.png";
  const truth = JSON.parse(readFileSync(path.join(root, "datasets/synthetic-v1/ground_truth/FS-000002.json"), "utf8"));
  await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await navigate("/invoices");
  await selectTab({ evaluate, until }, "Déposer");
  await until(() => evaluate("!!document.querySelector('input[type=file]')"), "rotated invoice upload form");
  await pause(500);
  const { root: document } = await command("DOM.getDocument");
  const { nodeId } = await command("DOM.querySelector", { nodeId: document.nodeId, selector: "input[type=file]" });
  await command("DOM.setFileInputFiles", { nodeId, files: [path.join(root, "datasets/synthetic-v1/documents", filename)] });
  await until(() => evaluate("!document.querySelector('button[type=submit]').disabled"), "rotated image selected");
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate(`!!Array.from(document.querySelectorAll('a')).find(a => a.innerText === ${JSON.stringify(filename)})`), "rotated image stored");
  await evaluate(`Array.from(document.querySelectorAll('a')).find(a => a.innerText === ${JSON.stringify(filename)}).click()`);
  await until(() => evaluate("!!document.getElementById('review-amount_ht')"), "rotated OCR and arithmetic completion", 120000);
  const saved = await evaluate(`(async () => {
    const account = await (await fetch('http://localhost:8000/api/v1/auth/me', {credentials:'include'})).json();
    return (await fetch('http://localhost:8000/api/v1/invoices/' + location.pathname.split('/').at(-1) + '?organization_id=' + account.organizations[0].id, {credentials:'include'})).json();
  })()`);
  const ht = saved.extraction.fields.amount_ht;
  await selectTab({ evaluate, until }, "Montants");
  assert.equal(ht.value, truth.amount_ht, "calculated HT matches generated truth after actual rotated OCR");
  assert.equal(ht.source, "inferred");
  assert.ok(ht.confidence <= .55 && ht.evidence.includes("Lecture initiale HT") && ht.evidence.includes("TTC"));
  assert.equal(saved.status, "requires_validation");
  assert.ok(saved.issues.some(issue => issue.code === "inferred_value" && issue.field === "amount_ht"));
  assert.ok(await evaluate("document.body.innerText.includes('Calculé · à valider')"));
  await evaluate("document.getElementById('review-amount_ht').parentElement.querySelector('summary').click()");
  assert.ok(await evaluate("document.body.innerText.includes('Lecture initiale HT')"), "arithmetic and original OCR reading are visible beside the form field");
  await screenshot("reconciled-ht-desktop.png");
  await command("Page.reload");
  await until(() => evaluate(`document.getElementById('review-amount_ht')?.value === ${JSON.stringify(truth.amount_ht)}`), "calculated HT persisted after reload");
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await pause(400);
  assert.equal(await evaluate("document.documentElement.scrollWidth <= window.innerWidth"), true);
  await screenshot("reconciled-ht-mobile.png");
  console.log("PASS: actual rotated scan, weak HT replaced by TTC minus VAT, original reading retained, mandatory review, persistence and mobile label");
}
