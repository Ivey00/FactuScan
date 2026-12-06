export const appearanceColors = [
  { id: "pink", label: "Rose", swatch: "#db2777" },
  { id: "green", label: "Vert", swatch: "#059669" },
  { id: "sky", label: "Bleu ciel", swatch: "#0284c7" },
  { id: "blue", label: "FactuScan", swatch: "#6d28d9" },
  { id: "gold", label: "Or", swatch: "#ca8a04" },
  { id: "violet", label: "Violet", swatch: "#9333ea" },
] as const;

export type AppearanceColor = typeof appearanceColors[number]["id"];
export type AppearanceMode = "light" | "dark";
export const appearanceKey = "factuscan.appearance";
export const defaultAppearance = "light:blue";

export function validAppearance(value: string | null): boolean {
  if (!value) return false;
  const parts = value.split(":");
  const [mode, color] = parts;
  return parts.length === 2 && (mode === "light" || mode === "dark") && appearanceColors.some(item => item.id === color);
}

// Runs before the first paint so a saved dark theme never flashes light.
export const appearanceBootstrap = `(() => {
  let value = '${defaultAppearance}';
  try { const stored = localStorage.getItem('${appearanceKey}');
    if (stored && /^(light|dark):(${appearanceColors.map(color => color.id).join("|")})$/.test(stored)) value = stored;
  } catch {}
  const [mode, color] = value.split(':');
  document.documentElement.dataset.mode = mode;
  document.documentElement.dataset.accent = color;
  document.documentElement.classList.toggle('dark', mode === 'dark');
})();`;
