"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getStoredToken, setStoredToken } from "@/lib/api-client";
import { authApi } from "@/services/api";
import type { User, UserSettings } from "@/types";

interface AuthContextValue {
  user: User | null;
  settings: UserSettings | null;
  loading: boolean;
  theme: "light" | "dark";
  setThemeMode: (mode: "light" | "dark" | "system") => Promise<void>;
  toggleTheme: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, full_name: string, password: string, target_role?: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  setUserState: (user: User) => void;
  setSettingsState: (settings: UserSettings) => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function applyDomTheme(mode: "light" | "dark" | "system"): "light" | "dark" {
  const prefersDark =
    typeof window !== "undefined" &&
    window.matchMedia &&
    window.matchMedia("(prefers-color-scheme: dark)").matches;
  const resolved: "light" | "dark" = mode === "system" ? (prefersDark ? "dark" : "light") : mode;
  if (typeof document !== "undefined") {
    document.documentElement.classList.toggle("dark", resolved === "dark");
    localStorage.setItem("careerforge_theme", mode);
  }
  return resolved;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [theme, setTheme] = useState<"light" | "dark">("light");

  const refreshUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setSettings(null);
      setLoading(false);
      return;
    }
    try {
      const [me, userSettings] = await Promise.all([authApi.me(), authApi.getSettings()]);
      setUser(me);
      setSettings(userSettings);
      const resolved = applyDomTheme(userSettings.theme || "system");
      setTheme(resolved);
    } catch {
      setStoredToken(null);
      setUser(null);
      setSettings(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const savedTheme = (typeof window !== "undefined" ? localStorage.getItem("careerforge_theme") : null) as
      | "light"
      | "dark"
      | "system"
      | null;
    setTheme(applyDomTheme(savedTheme || "light"));
    refreshUser();
  }, [refreshUser]);

  const setThemeMode = useCallback(
    async (mode: "light" | "dark" | "system") => {
      const resolved = applyDomTheme(mode);
      setTheme(resolved);
      if (getStoredToken()) {
        try {
          const updated = await authApi.updateSettings({ theme: mode });
          setSettings(updated);
        } catch {
          // ignore if unauthenticated
        }
      }
    },
    []
  );

  const toggleTheme = useCallback(async () => {
    const next = theme === "dark" ? "light" : "dark";
    await setThemeMode(next);
  }, [theme, setThemeMode]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await authApi.login({ email, password });
      setStoredToken(res.access_token);
      setUser(res.user);
      const s = await authApi.getSettings();
      setSettings(s);
      setTheme(applyDomTheme(s.theme));
      router.push("/dashboard");
    },
    [router]
  );

  const register = useCallback(
    async (email: string, full_name: string, password: string, target_role?: string) => {
      const res = await authApi.register({ email, full_name, password, target_role });
      setStoredToken(res.access_token);
      setUser(res.user);
      const s = await authApi.getSettings();
      setSettings(s);
      setTheme(applyDomTheme(s.theme));
      router.push("/dashboard");
    },
    [router]
  );

  const logout = useCallback(async () => {
    try {
      if (getStoredToken()) {
        await authApi.logout();
      }
    } catch {
      // ignore network failures during logout
    } finally {
      setStoredToken(null);
      setUser(null);
      setSettings(null);
      router.push("/login");
    }
  }, [router]);

  return (
    <AuthContext.Provider
      value={{
        user,
        settings,
        loading,
        theme,
        setThemeMode,
        toggleTheme,
        login,
        register,
        logout,
        refreshUser,
        setUserState: setUser,
        setSettingsState: setSettings,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
