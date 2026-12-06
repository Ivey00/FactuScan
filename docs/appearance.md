# Appearance preferences

Use the palette button in the application's top bar or on the login/registration
pages to open **Votre apparence**. Choose **Clair** or **Sombre**, then **Rose**,
**Vert**, **Bleu ciel**, **Bleu actuel**, **Or** or **Violet**. Changes apply
immediately; **Terminer** or Escape closes the panel.

The default remains light mode with the existing blue/indigo accent. “Recent blue”
is interpreted as that existing blue. Preferences belong to the browser/device,
remain across reloads and sign-in/out, and synchronize between tabs. They are
stored separately from authentication in `localStorage` as `factuscan.appearance`.
If storage is unavailable, the controls still work for the current page. Invalid
stored values fall back to the default.

The root layout applies the saved choice before first paint. The existing
neumorphic surfaces, shadows, fields, navigation, dialogs, toasts and accent
buttons use the same shared theme tokens. Dark-mode accent text and filled
buttons have separate colors to retain readable contrast. Status colors keep
their meanings across all palettes.

## Verification

With the Docker application running:

```powershell
node scripts/check-auth-ui.mjs --themes-flow --docker
```

This checks all twelve combinations, contrast for body/secondary/accent text and
filled buttons, dark input text, saved preferences after reload, a 390px mobile
header/panel, Escape dismissal, authentication-page controls and blocked/invalid
browser storage. Screenshots are saved under ignored `.qa/`.

Verified on 20 November 2026: all twelve combinations and the browser checks above
passed; frontend lint and the Linux production build (including TypeScript) passed.
The Docker frontend and image delivery archive include the appearance controls.
