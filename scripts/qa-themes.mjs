import assert from "node:assert/strict";
import { selectTab } from "./qa-tabs.mjs";

function luminance(color) {
  const values = color.match(/[\d.]+/g).slice(0, 3).map(Number).map(value => {
    const channel = value / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return values[0] * 0.2126 + values[1] * 0.7152 + values[2] * 0.0722;
}

function contrast(first, second) {
  const values = [luminance(first), luminance(second)].sort((a, b) => b - a);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

export async function checkThemes({ navigate, evaluate, until, command, screenshot }) {
  const click = label => evaluate(`Array.from(document.querySelectorAll('button')).find(b => b.getClientRects().length && b.innerText === ${JSON.stringify(label)}).click()`);
  const open = async () => {
    await until(() => evaluate("!!document.querySelector('[aria-label=\"Personnaliser l’apparence\"]')"), "appearance button");
    await evaluate("document.querySelector('[aria-label=\"Personnaliser l’apparence\"]').click()");
    await until(() => evaluate("document.querySelector('[role=dialog]')?.innerText.includes('Votre apparence')"), "appearance panel");
  };
  await open();
  for (const [id, label] of [["pink", "Rose"], ["green", "Vert"], ["sky", "Bleu ciel"], ["blue", "FactuScan"], ["gold", "Or"], ["violet", "Violet"]]) {
    await click(label);
    for (const [mode, modeLabel] of [["light", "Clair"], ["dark", "Sombre"]]) {
      await click(modeLabel);
      await until(() => evaluate(`document.documentElement.dataset.mode === '${mode}' && document.documentElement.dataset.accent === '${id}'`), `${mode} ${id}`);
      const colors = await evaluate(`(() => {
        const sample = document.createElement('span'); document.body.append(sample);
        const result = {};
        for (const key of ['surface','background','text','muted-text','brand-hover','brand-button','danger-button']) {
          sample.style.color = 'var(--' + key + ')'; result[key] = getComputedStyle(sample).color;
        }
        result.body = getComputedStyle(document.body).backgroundColor;
        sample.remove(); return result;
      })()`);
      assert.equal(colors.body, colors.background, "body follows the selected canvas token");
      for (const key of ["text", "muted-text", "brand-hover"]) assert.ok(contrast(colors[key], colors.surface) >= 4.5, `${id} ${mode}: ${key} contrast`);
      for (const key of ["brand-button", "danger-button"]) assert.ok(contrast("rgb(255,255,255)", colors[key]) >= 4.5, `${id} ${mode}: button contrast`);
    }
  }
  await click("Or");
  await screenshot("appearance-dark-gold-desktop.png");
  await click("Terminer");
  await navigate("/clients");
  await selectTab({ evaluate, until }, "Nouveau dossier");
  assert.equal(await evaluate("getComputedStyle(document.getElementById('client-name')).webkitTextFillColor"), "rgb(240, 241, 247)");
  await command("Page.reload");
  await until(() => evaluate("document.documentElement.dataset.mode === 'dark' && document.documentElement.dataset.accent === 'gold'"), "saved appearance after reload");
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await until(() => evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "mobile header fits");
  await open();
  assert.equal(await evaluate("document.querySelector('[role=dialog]').scrollWidth <= document.querySelector('[role=dialog]').clientWidth"), true);
  await screenshot("appearance-dark-gold-mobile.png");
  await click("Rose");
  await click("Clair");
  await screenshot("appearance-light-pink-mobile.png");
  await command("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  await command("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  await until(() => evaluate("!document.querySelector('[role=dialog]')"), "Escape closes appearance panel");
  await navigate("/register");
  await open();
  assert.equal(await evaluate("document.querySelector('[role=dialog]').innerText.includes('Rose')"), true, "appearance available on authentication pages");
  await evaluate("window.savedStorageSet = Storage.prototype.setItem; Storage.prototype.setItem = () => { throw new Error('Blocked for QA'); }");
  await click("Sombre");
  assert.equal(await evaluate("document.documentElement.dataset.mode"), "dark", "mode works when storage is blocked");
  await evaluate("Storage.prototype.setItem = window.savedStorageSet; delete window.savedStorageSet; localStorage.setItem('factuscan.appearance', 'invalid-theme')");
  await command("Page.reload");
  await until(() => evaluate("document.documentElement.dataset.mode === 'light' && document.documentElement.dataset.accent === 'blue'"), "invalid preference falls back safely");
  await evaluate("localStorage.removeItem('factuscan.appearance')");
  await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  console.log("PASS: 12 theme combinations, readable colors/fields, persistence, mobile layout, Escape, auth pages and blocked/invalid storage");
}
