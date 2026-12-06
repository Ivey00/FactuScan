import assert from "node:assert/strict";
import { selectTab } from "./qa-tabs.mjs";

export async function checkClientManagement({ evaluate, until, fill, command }) {
  const click = (name) => evaluate(`Array.from(document.querySelectorAll('button')).find(b => b.getClientRects().length && b.innerText === ${JSON.stringify(name)}).click()`);
  await selectTab({ evaluate, until }, "Nouveau dossier");
  await fill("client-name", "Deuxième client gratuit");
  await evaluate("document.querySelector('button[type=submit]').click()");
  await until(() => evaluate("document.body.innerText.includes('Le plan Gratuit comprend un dossier client.')"), "Free limit remains enforced");
  await until(() => evaluate("!!document.querySelector('[role=dialog]')"), "plans panel for Free folder limit");
  await click("Fermer");
  await until(() => evaluate("!document.querySelector('[role=dialog]')"), "plans dismissed");
  await selectTab({ evaluate, until }, "Mes dossiers");
  await click("Renommer");
  await until(() => evaluate("!!document.querySelector('input[id^=rename-]')"), "rename dialog");
  const inputId = await evaluate("document.querySelector('input[id^=rename-]').id");
  await fill(inputId, "Client renommé UI");
  await click("Enregistrer");
  await until(() => evaluate("Array.from(document.querySelectorAll('h2')).some(h => h.innerText === 'Client renommé UI')"), "renamed client");
  await click("Supprimer");
  await until(() => evaluate("!!document.querySelector('[role=dialog]')"), "delete confirmation dialog");
  await click("Confirmer la suppression");
  await until(() => evaluate("!document.querySelector('[role=dialog]') && !document.body.innerText.includes('Client renommé UI')"), "empty-folder deletion");
  await click("Voir les offres");
  await until(() => evaluate("!!document.querySelector('[role=dialog]')"), "plans panel");
  await click("Choisir Pro");
  await until(() => evaluate("!document.querySelector('[role=dialog]')"), "Pro activation");
  await command("Page.reload");
  await until(() => evaluate("document.body.innerText.includes('Plan Pro') && !!document.getElementById('client-name')"), "explicit local Pro plan");
  for (const name of ["Client test OCR", "Second client Pro"]) {
    await selectTab({ evaluate, until }, "Nouveau dossier");
    await fill("client-name", name);
    await evaluate("document.querySelector('button[type=submit]').click()");
    await until(() => evaluate(`Array.from(document.querySelectorAll('h2')).some(h => h.innerText === ${JSON.stringify(name)})`), `Pro folder: ${name}`);
  }
  console.log("PASS: Free limit, rename/delete empty folder, Pro activation from plans panel, multiple Pro folders");
}

export async function checkReprocessingAndProtectedDeletion({ evaluate, until, navigate }) {
  const invoicePath = await evaluate("location.pathname");
  await evaluate("window.confirm = () => true");
  await evaluate("Array.from(document.querySelectorAll('button')).find(b => b.innerText === 'Relire le document').click()");
  await until(() => evaluate("document.body.innerText.includes('Nouvelle lecture programmée')"), "reprocessing queued");
  await until(() => evaluate("document.getElementById('review-invoice_number')?.value === 'NS-2026-0148'"), "updated extraction after reprocessing", 120000);
  const pages = await evaluate(`(async () => {
    const account = await (await fetch('http://localhost:8000/api/v1/auth/me', { credentials: 'include' })).json();
    const usage = await (await fetch('http://localhost:8000/api/v1/usage?organization_id=' + account.organizations[0].id, { credentials: 'include' })).json();
    return usage.pages;
  })()`);
  assert.equal(pages, 1, "reprocessing must not charge again");
  await navigate("/clients");
  await until(() => evaluate("document.body.innerText.includes('Client test OCR')"), "folders loaded");
  await evaluate(`(() => {
    const heading = Array.from(document.querySelectorAll('h2')).find(h => h.innerText === 'Client test OCR');
    Array.from(heading.closest('section').querySelectorAll('button')).find(b => b.innerText === 'Supprimer').click();
  })()`);
  await evaluate("Array.from(document.querySelectorAll('button')).find(b => b.innerText === 'Confirmer la suppression').click()");
  await until(() => evaluate("document.body.innerText.includes('Ce dossier contient des factures')"), "non-empty folder protected");
  await evaluate("Array.from(document.querySelectorAll('button')).find(b => b.innerText === 'Annuler').click()");
  await navigate(invoicePath);
  await until(() => evaluate("document.getElementById('review-invoice_number')?.value === 'NS-2026-0148'"), "original invoice preserved");
  console.log("PASS: reprocessing without usage charge, invoice-folder deletion blocked");
}
