import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { selectTab, confirmReview } from "./qa-tabs.mjs";

export async function checkNoiseAndDuplicateResolution({ root, navigate, evaluate, fill, until, pause, command, screenshot }) {
  const originalPath = await evaluate("location.pathname");
  const click = label => evaluate(`Array.from(document.querySelectorAll('button')).find(button => button.innerText === ${JSON.stringify(label)}).click()`);
  const validationDisabled = () => evaluate("Array.from(document.querySelectorAll('button')).find(button => button.innerText === 'Valider la facture')?.disabled");
  await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await selectTab({ evaluate, until }, "Vérification");
  await confirmReview({ evaluate, until });
  await click("Enregistrer la vérification");
  await until(async () => (await validationDisabled()) === false, "validation enabled after eight saved confirmations");

  async function uploadFile(relative, filename, excludePath = "") {
    await navigate("/invoices");
    await selectTab({ evaluate, until }, "Déposer");
    await until(() => evaluate("!!document.querySelector('input[type=file]')"), "upload form");
    await pause(500);
    const { root: document } = await command("DOM.getDocument");
    const { nodeId } = await command("DOM.querySelector", { nodeId: document.nodeId, selector: "input[type=file]" });
    await command("DOM.setFileInputFiles", { nodeId, files: [path.join(root, relative)] });
    await until(() => evaluate("!document.querySelector('button[type=submit]').disabled"), "file selected");
    await evaluate("document.querySelector('button[type=submit]').click()");
    const expression = `Array.from(document.querySelectorAll('a')).find(a => a.innerText === ${JSON.stringify(filename)} && a.getAttribute('href') !== ${JSON.stringify(excludePath)})`;
    await until(() => evaluate(`!!(${expression})`), "uploaded file in list");
    const href = await evaluate(`(${expression}).getAttribute('href')`);
    await navigate(href);
    await until(() => evaluate("!!document.getElementById('review-ice')"), "extraction completed", 120000);
    return href;
  }

  const duplicatePath = await uploadFile("datasets/demo/facture-demo.pdf", "facture-demo.pdf", originalPath);
  await navigate(originalPath);
  await until(() => evaluate("!!document.getElementById('review-ice')"), "original review");
  await click("Relancer les contrôles");
  await until(() => evaluate("!!document.querySelector('[data-testid=duplicate-notice]')"), "specific duplicate block notice");
  assert.equal(await validationDisabled(), true, "duplicates remain a server-side blocker");
  await until(() => evaluate(`Array.from(document.querySelectorAll('[data-testid=duplicate-notice] a')).some(a => a.getAttribute('href') === ${JSON.stringify(duplicatePath)})`), "matching duplicate link loaded");
  assert.ok(await evaluate("document.getElementById('validation-availability').innerText.includes('8/8')"));
  await screenshot("duplicate-validation-blocked.png");

  await navigate(duplicatePath);
  await until(() => evaluate("!!document.getElementById('review-ice')"), "spare duplicate review");
  await selectTab({ evaluate, until }, "Validation");
  await click("Écarter ce document");
  await fill("review-reason", "Copie importée en double pendant le test UI");
  await click("Confirmer la mise à l’écart");
  await until(() => evaluate("document.body.innerText.includes('Document écarté des validations et exports.')"), "duplicate set aside");
  await navigate(originalPath);
  await until(() => evaluate("!!document.getElementById('review-ice')"), "original after duplicate rejection");
  await click("Relancer les contrôles");
  await until(async () => (await validationDisabled()) === false, "validation enabled after duplicate resolution and recheck");
  await click("Valider la facture");
  await until(() => evaluate("document.body.innerText.includes('Validée par Test Interface')"), "actual successful approval");
  await screenshot("duplicate-resolved-validation.png");

  await uploadFile("datasets/synthetic-v1/documents/FS-000011-noise.png", "FS-000011-noise.png");
  const truth = JSON.parse(readFileSync(path.join(root, "datasets/synthetic-v1/ground_truth/FS-000011.json"), "utf8"));
  const invoice = await evaluate(`(async () => {
    const account = await (await fetch('http://localhost:8000/api/v1/auth/me', {credentials:'include'})).json();
    return (await fetch('http://localhost:8000/api/v1/invoices/' + location.pathname.split('/').at(-1) + '?organization_id=' + account.organizations[0].id, {credentials:'include'})).json();
  })()`);
  for (const field of ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency"])
    assert.equal(invoice.extraction.fields[field].value, truth[field], `actual noisy OCR: ${field}`);
  assert.deepEqual(invoice.extraction.fields.vat.map(v => [v.rate, v.amount.value]), truth.vat.map(v => [v.rate, v.amount]));
  assert.notEqual(invoice.status, "validated");
  await screenshot("noise-recovered-desktop.png");
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await pause(400);
  assert.equal(await evaluate("document.documentElement.scrollWidth <= window.innerWidth"), true);
  await screenshot("noise-recovered-mobile.png");
  console.log("PASS: validation enabled after saved confirmations, explicit duplicate links, non-destructive duplicate rejection, successful recheck/approval, complete real noisy OCR and mobile detail");
}
