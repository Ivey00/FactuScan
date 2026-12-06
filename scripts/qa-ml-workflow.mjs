import assert from "node:assert/strict";
import { selectTab } from "./qa-tabs.mjs";

export async function checkModelConfidence({ evaluate, until, screenshot }) {
  const invoice = await evaluate(`(async () => {
    const account = await (await fetch('http://localhost:8000/api/v1/auth/me', {credentials: 'include'})).json();
    const id = location.pathname.split('/').at(-1);
    return (await fetch('http://localhost:8000/api/v1/invoices/' + id + '?organization_id=' + account.organizations[0].id, {credentials: 'include'})).json();
  })()`);
  assert.equal(invoice.extraction.version, "layout-context-v6+field-confidence-v1", "real Celery processing persisted trained model version");
  assert.notEqual(invoice.status, "validated", "model cannot approve invoices");
  assert.equal(invoice.extraction.fields.ice.value, "001234567890123");
  assert.equal(invoice.extraction.fields.amount_ttc.value, "1200.00");
  for (const key of ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency"]) {
    const field = invoice.extraction.fields[key];
    assert.ok(field.confidence >= 0 && field.confidence <= 1, key);
    assert.ok(field.evidence.includes("modèle ML synthétique"), `${key}: learned confidence recorded`);
  }
  await selectTab({ evaluate, until }, "Champs extraits");
  await evaluate(`(() => {
    const evidence = Array.from(document.querySelectorAll('summary')).find(s => s.innerText === 'Éléments détectés');
    if (!evidence.parentElement.open) evidence.click();
  })()`);
  assert.ok(await evaluate("document.body.innerText.includes('modèle ML synthétique')"), "model provenance readable in actual UI");
  await screenshot("ml-confidence-mobile.png");
  console.log("PASS: real Celery model inference, saved provenance/version, unchanged invoice values, bounded confidence and visible review evidence");
}
