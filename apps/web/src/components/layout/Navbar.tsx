"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Search,
  Sun,
  Moon,
  Menu,
  X,
  Compass,
  ShieldCheck,
  User,
  PlusCircle,
  Bell,
} from "lucide-react";
import { useApp } from "@/components/providers/AppProviders";
import type { Locale } from "@/i18n/messages";

export function Navbar() {
  const pathname = usePathname();
  const { theme, toggleTheme, locale, setLocale, t, user, setCommandOpen } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { href: "/", label: t("navHome") },
    { href: "/discover", label: t("navDiscover") },
    { href: "/discover?status=closing_soon", label: t("navClosingSoon") },
    { href: "/categories", label: t("navCategories") },
    { href: "/organisations", label: t("navOrganisations") },
    { href: "/submit", label: t("navSubmit") },
    { href: "/about", label: t("navAbout") },
  ];

  const isAdmin = user?.roles?.some((r) => r === "admin" || r === "reviewer");

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-bg/90 backdrop-blur-md">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-3">
        {/* Brand Mark */}
        <Link href="/" className="flex items-center gap-2.5 flex-shrink-0 group" aria-label="COMPETEX Sri Lanka Home">
          <span className="h-8 w-8 rounded-sm cta-gradient flex items-center justify-center font-display font-bold text-sm tracking-tight">
            CX
          </span>
          <div className="leading-none">
            <span className="font-display font-bold text-base tracking-tight text-fg block">
              COMPETEX
            </span>
            <span className="text-[10px] font-medium uppercase tracking-widest text-fg-subtle block">
              Sri Lanka
            </span>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav aria-label="Primary" className="hidden lg:flex items-center gap-1">
          {navItems.map((item) => {
            const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href.split("?")[0]);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-2 rounded-sm text-sm font-medium transition-colors ${
                  active ? "text-fg bg-surface-2" : "text-fg-muted hover:text-fg hover:bg-surface-1"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        {/* Actions */}
        <div className="flex items-center gap-1.5 sm:gap-2">
          {/* ⌘K Search Trigger */}
          <button
            type="button"
            onClick={() => setCommandOpen(true)}
            aria-label="Open search palette"
            className="h-10 sm:h-9 px-2.5 sm:px-3 inline-flex items-center gap-2 rounded-sm border border-border bg-surface-1 hover:border-border-strong text-fg-muted hover:text-fg text-xs transition-colors"
          >
            <Search className="h-4 w-4" aria-hidden="true" />
            <span className="hidden md:inline">Search…</span>
            <kbd className="hidden md:inline-flex items-center px-1.5 py-0.5 text-[10px] font-mono rounded bg-surface-2 border border-border text-fg-subtle">
              ⌘K
            </kbd>
          </button>

          {/* Language Switcher */}
          <label className="sr-only" htmlFor="locale-select">Language</label>
          <select
            id="locale-select"
            value={locale}
            onChange={(e) => setLocale(e.target.value as Locale)}
            className="h-10 sm:h-9 px-2 rounded-sm border border-border bg-surface-1 text-xs font-medium text-fg-muted hover:text-fg cursor-pointer"
          >
            <option value="en">EN</option>
            <option value="si">සිං</option>
            <option value="ta">தமி</option>
          </select>

          {/* Theme Toggle */}
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
            className="h-10 w-10 sm:h-9 sm:w-9 inline-flex items-center justify-center rounded-sm border border-border bg-surface-1 hover:border-border-strong text-fg-muted hover:text-fg transition-colors"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" aria-hidden="true" /> : <Moon className="h-4 w-4" aria-hidden="true" />}
          </button>

          {/* Auth / Profile */}
          {user ? (
            <div className="hidden sm:flex items-center gap-1.5">
              {isAdmin && (
                <Link
                  href="/admin"
                  className="h-9 px-2.5 inline-flex items-center gap-1.5 rounded-sm border border-border bg-surface-1 hover:border-border-strong text-xs font-medium text-fg"
                >
                  <ShieldCheck className="h-3.5 w-3.5 text-accent" aria-hidden="true" />
                  <span>{t("navAdmin")}</span>
                </Link>
              )}
              <Link
                href="/organiser"
                className="h-9 px-2.5 inline-flex items-center gap-1.5 rounded-sm border border-border bg-surface-1 hover:border-border-strong text-xs font-medium text-fg-muted hover:text-fg"
              >
                <PlusCircle className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden xl:inline">Organiser</span>
              </Link>
              <Link
                href="/dashboard"
                className="h-9 px-3 inline-flex items-center gap-1.5 rounded-sm cta-gradient text-xs font-semibold"
              >
                <User className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="max-w-[96px] truncate">{user.full_name.split(" ")[0]}</span>
              </Link>
            </div>
          ) : (
            <Link
              href="/auth"
              className="hidden sm:inline-flex h-9 px-3.5 items-center gap-1.5 rounded-sm cta-gradient text-xs font-semibold transition-all"
            >
              {t("navSignIn")}
            </Link>
          )}

          {/* Mobile Drawer Trigger */}
          <button
            type="button"
            onClick={() => setMobileOpen((o) => !o)}
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileOpen}
            className="lg:hidden h-10 w-10 inline-flex items-center justify-center rounded-sm border border-border bg-surface-1 text-fg"
          >
            {mobileOpen ? <X className="h-5 w-5" aria-hidden="true" /> : <Menu className="h-5 w-5" aria-hidden="true" />}
          </button>
        </div>
      </div>

      {/* Mobile Navigation Drawer */}
      {mobileOpen && (
        <div className="lg:hidden border-t border-border bg-surface-1 px-4 py-4 space-y-2">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className="flex items-center gap-2 min-h-[44px] px-3 rounded-sm text-sm font-medium text-fg hover:bg-surface-2"
            >
              <Compass className="h-4 w-4 text-fg-subtle" aria-hidden="true" />
              {item.label}
            </Link>
          ))}
          <div className="pt-2 border-t border-border flex flex-wrap gap-2">
            {user ? (
              <>
                <Link
                  href="/dashboard"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 min-h-[44px] inline-flex items-center justify-center gap-2 rounded-sm cta-gradient text-sm font-semibold px-4"
                >
                  <Bell className="h-4 w-4" aria-hidden="true" />
                  {t("navDashboard")}
                </Link>
                <Link
                  href="/organiser"
                  onClick={() => setMobileOpen(false)}
                  className="min-h-[44px] inline-flex items-center justify-center rounded-sm border border-border bg-surface-2 px-4 text-sm font-medium text-fg"
                >
                  Organiser
                </Link>
                {isAdmin && (
                  <Link
                    href="/admin"
                    onClick={() => setMobileOpen(false)}
                    className="min-h-[44px] inline-flex items-center justify-center rounded-sm border border-border bg-surface-2 px-4 text-sm font-medium text-fg"
                  >
                    Admin
                  </Link>
                )}
              </>
            ) : (
              <Link
                href="/auth"
                onClick={() => setMobileOpen(false)}
                className="w-full min-h-[44px] inline-flex items-center justify-center rounded-sm cta-gradient text-sm font-semibold"
              >
                {t("navSignIn")} / Register
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
