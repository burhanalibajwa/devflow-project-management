import { create } from "zustand";

import * as authService from "../services/authService";

export const useAuthStore = create((set, get) => ({
  user: null,
  status: "idle", // idle | loading | authenticated | unauthenticated
  error: null,

  async bootstrap() {
    const hasToken = !!localStorage.getItem("devflow_access_token");
    if (!hasToken) {
      set({ status: "unauthenticated" });
      return;
    }
    set({ status: "loading" });
    try {
      const user = await authService.fetchProfile();
      set({ user, status: "authenticated", error: null });
    } catch {
      set({ user: null, status: "unauthenticated" });
    }
  },

  async login(email, password) {
    set({ status: "loading", error: null });
    try {
      const user = await authService.loginUser({ email, password });
      set({ user, status: "authenticated" });
      return user;
    } catch (err) {
      set({ status: "unauthenticated", error: extractError(err) });
      throw err;
    }
  },

  async register(payload) {
    set({ status: "loading", error: null });
    try {
      const user = await authService.registerUser(payload);
      set({ user, status: "authenticated" });
      return user;
    } catch (err) {
      set({ status: "unauthenticated", error: extractError(err) });
      throw err;
    }
  },

  async logout() {
    await authService.logoutUser();
    set({ user: null, status: "unauthenticated" });
  },

  async refreshProfile() {
    const user = await authService.fetchProfile();
    set({ user });
    return user;
  },

  setUser(user) {
    set({ user });
  },
}));

function extractError(err) {
  const data = err?.response?.data;
  if (!data) return "Something went wrong. Please try again.";
  if (typeof data.detail === "string") return data.detail;
  if (data.errors) {
    const first = Object.values(data.errors)[0];
    return Array.isArray(first) ? first[0] : String(first);
  }
  return "Something went wrong. Please try again.";
}
