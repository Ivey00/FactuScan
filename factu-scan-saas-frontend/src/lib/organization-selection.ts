"use client";

import { useSyncExternalStore } from "react";

const key = "factuscan-active-organization";
const event = "factuscan-organization-change";
const subscribe = (listener: () => void) => { window.addEventListener(event, listener); return () => window.removeEventListener(event, listener); };
function snapshot() { try { return window.sessionStorage.getItem(key) ?? ""; } catch { return ""; } }

export function selectOrganization(id: string) {
  try { window.sessionStorage.setItem(key, id); } catch { /* The default organization remains available if storage is disabled. */ }
  window.dispatchEvent(new Event(event));
}

export function useSelectedOrganization() {
  return useSyncExternalStore(subscribe, snapshot, () => "");
}
