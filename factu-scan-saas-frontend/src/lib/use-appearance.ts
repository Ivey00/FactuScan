"use client";

import { useSyncExternalStore } from "react";
import { appearanceKey, defaultAppearance, validAppearance, type AppearanceColor, type AppearanceMode } from "./appearance";

const eventName = "factuscan:appearance-change";

function apply(value: string) {
  const [mode, color] = (validAppearance(value) ? value : defaultAppearance).split(":");
  document.documentElement.dataset.mode = mode;
  document.documentElement.dataset.accent = color;
  document.documentElement.classList.toggle("dark", mode === "dark");
}

function subscribe(listener: () => void) {
  const onStorage = (event: StorageEvent) => {
    if (event.key === appearanceKey || event.key === null) {
      apply(event.newValue ?? defaultAppearance);
      listener();
    }
  };
  window.addEventListener(eventName, listener);
  window.addEventListener("storage", onStorage);
  return () => {
    window.removeEventListener(eventName, listener);
    window.removeEventListener("storage", onStorage);
  };
}

function snapshot() {
  return `${document.documentElement.dataset.mode ?? "light"}:${document.documentElement.dataset.accent ?? "blue"}`;
}

export function useAppearance() {
  const value = useSyncExternalStore(subscribe, snapshot, () => defaultAppearance);
  const [mode, color] = value.split(":") as [AppearanceMode, AppearanceColor];
  const setAppearance = (next: { mode: AppearanceMode; color: AppearanceColor }) => {
    const selection = `${next.mode}:${next.color}`;
    apply(selection);
    try { localStorage.setItem(appearanceKey, selection); } catch { /* Still usable when storage is unavailable. */ }
    window.dispatchEvent(new Event(eventName));
  };
  return { mode, color, setAppearance };
}
