"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { UserMeOut } from "@competex/api-client";
import { api } from "@/lib/api";
import { type Locale, translate } from "@/i18n/messages";

type Theme = "dark" | "light";

interface AppContextValue {
  theme: Theme;
  toggleTheme: () => void;
  locale: Locale;
  setLocale: (loc: Locale) => void;
  t: (key: string) => string;
  user: UserMeOut | null;
  refreshUser: () => Promise<void>;
  setUser: (u: UserMeOut | null) => void;
  commandOpen: boolean;
  setCommandOpen: (open: boolean) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProviders({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { staleTime: 30_000, retry: 1 },
        },
      }),
  );
  const [theme, setTheme] = useState<Theme>("dark");
  const [locale, setLocaleState] = useState<Locale>("en");
  const [user, setUser] = useState<UserMeOut | null>(null);
  const [commandOpen, setCommandOpen] = useState(false);

  const refreshUser = useCallback(async () => {
    try {
      const u = await api.me();
      setUser(u);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    const savedTheme = (localStorage.getItem("competex_theme") as Theme | null) || "dark";
    setTheme(savedTheme);
    document.documentElement.setAttribute("data-theme", savedTheme);

    const savedLocale = (localStorage.getItem("competex_locale") as Locale | null) || "en";
    setLocaleState(savedLocale);
    document.documentElement.lang = savedLocale;

    void refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCommandOpen((prev) => !prev);
      }
      if (e.key === "Escape") {
        setCommandOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => {
      const next: Theme = prev === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("competex_theme", next);
      return next;
    });
  }, []);

  const setLocale = useCallback((loc: Locale) => {
    setLocaleState(loc);
    document.documentElement.lang = loc;
    localStorage.setItem("competex_locale", loc);
  }, []);

  const t = useCallback((key: string) => translate(locale, key), [locale]);

  return (
    <QueryClientProvider client={queryClient}>
      <AppContext.Provider
        value={{
          theme,
          toggleTheme,
          locale,
          setLocale,
          t,
          user,
          refreshUser,
          setUser,
          commandOpen,
          setCommandOpen,
        }}
      >
        {children}
      </AppContext.Provider>
    </QueryClientProvider>
  );
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProviders");
  return ctx;
}
