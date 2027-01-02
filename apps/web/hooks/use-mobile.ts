"use client";
import { useSyncExternalStore } from "react";
const query = "(max-width: 767px)";
function subscribe(notify: () => void) {
  const mobile = window.matchMedia(query);
  mobile.addEventListener("change", notify);
  return () => mobile.removeEventListener("change", notify);
}
export function useIsMobile() {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(query).matches,
    () => false,
  );
}
