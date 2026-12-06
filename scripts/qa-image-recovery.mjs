import path from "node:path";
import assert from "node:assert/strict";
import { selectTab } from "./qa-tabs.mjs";

export async function checkCalculatedTtc({ root, navigate, evaluate, until, pause, command, screenshot }) {
  await navigate("/invoices");
  await selectTab({ evaluate, until }, "Déposer");
  await until(() => evaluate("!!document.querySelector('input[type=file]')"), "inference sample upload form");
  await pause(500);
  const { root: document } = await command("DOM.getDocument");
  const { nodeId } = await command("DOM.querySelector", { nodeId: document.nodeId, selector: "input[type=file]" });
  await command("DOM.setFileInputFiles", { nodeId, files: [path.join(root, ".qa/inferred-ttc.pdf")] });
  await until(() => evaluate("!document.querySelector('button[type=submit]').disabled"), "inference file selected");
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate("!!Array.from(document.querySelectorAll('a')).find(a => a.innerText === 'inferred-ttc.pdf')"), "inference sample stored");
  await evaluate("Array.from(document.querySelectorAll('a')).find(a => a.innerText === 'inferred-ttc.pdf').click()");
  await until(() => evaluate("!!document.getElementById('review-amount_ttc')"), "calculated extraction", 120000);
  await selectTab({ evaluate, until }, "Champs extraits");
  const text = await evaluate("document.body.innerText");
  assert.match(text, /1\s200,00/, "calculated HT + VAT total");
  assert.ok(text.includes("Calculé · à valider"), "computed field must be distinct from extracted fields");
  await selectTab({ evaluate, until }, "Vérification");
  await selectTab({ evaluate, until }, "Validation");
  assert.ok(await evaluate("document.body.innerText.includes('validation humaine obligatoire') && document.body.innerText.includes('À valider')"), "inferred value requires review");
  await screenshot("calculated-ttc-desktop.png");
  console.log("PASS: missing TTC calculated from actual HT/VAT, explicit calculated label and mandatory review");
}
