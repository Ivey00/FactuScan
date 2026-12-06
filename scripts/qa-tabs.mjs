export async function selectTab({ evaluate, until }, label) {
  const expression = `Array.from(document.querySelectorAll('[role=tab]')).find(tab => tab.getClientRects().length && (tab.textContent.trim() === ${JSON.stringify(label)} || tab.textContent.trim().startsWith(${JSON.stringify(label + " ·")})))`;
  await until(() => evaluate(`!!(${expression}) && !(${expression}).disabled`), `tab available: ${label}`);
  await evaluate(`if ((${expression}).getAttribute('aria-selected') !== 'true') (${expression}).click()`);
  await until(() => evaluate(`(${expression})?.getAttribute('aria-selected') === 'true'`), `tab selected: ${label}`);
}

export async function confirmReview(context) {
  for (const name of ["Identité", "Montants"]) {
    await selectTab(context, name);
    await context.evaluate("document.querySelectorAll('#invoice-review input[type=checkbox]').forEach(input => { if (input.getClientRects().length && !input.checked) input.click(); })");
  }
}
