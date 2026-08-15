import { create } from "zustand";

const STORAGE_KEY = "devflow_theme";

function systemPrefersDark() {
  return window.matchMedia("(prefers-color-scheme: dark)").matches;
}

export function applyTheme(theme) {
  const isDark = theme === "dark" || (theme === "system" && systemPrefersDark());
  document.documentElement.classList.toggle("dark", isDark);
}

export const useThemeStore = create((set) => ({
  theme: localStorage.getItem(STORAGE_KEY) || "system",

  setTheme(theme) {
    localStorage.setItem(STORAGE_KEY, theme);
    applyTheme(theme);
    set({ theme });
  },
}));

// Keep in sync if the OS-level theme changes while "system" is selected.
if (window.matchMedia) {
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
    const current = localStorage.getItem(STORAGE_KEY) || "system";
    if (current === "system") applyTheme("system");
  });
}
