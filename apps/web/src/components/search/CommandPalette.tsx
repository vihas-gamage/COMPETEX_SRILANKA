"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Search, X, Trophy, Building2, Tag, ArrowRight, History } from "lucide-react";
import type { SearchSuggestionItem } from "@competex/api-client";
import { api } from "@/lib/api";
import { useApp } from "@/components/providers/AppProviders";

export function CommandPalette() {
  const router = useRouter();
  const { commandOpen, setCommandOpen, t } = useApp();
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchSuggestionItem[]>([]);
  const [totalMatches, setTotalMatches] = useState<number>(0);
  const [activeIndex, setActiveIndex] = useState(0);
  const [recent, setRecent] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!commandOpen) return;
    setTimeout(() => inputRef.current?.focus(), 30);
    try {
      const saved = JSON.parse(localStorage.getItem("competex_recent_searches") || "[]");
      if (Array.isArray(saved)) setRecent(saved.slice(0, 5));
    } catch {
      setRecent([]);
    }
  }, [commandOpen]);

  useEffect(() => {
    if (!commandOpen) return;
    let cancelled = false;
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.suggest(query);
        if (!cancelled) {
          setResults(res.suggestions);
          setTotalMatches(res.total_matches);
          setActiveIndex(0);
        }
      } catch {
        if (!cancelled) setResults([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 140);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [query, commandOpen]);

  function saveRecent(q: string) {
    const clean = q.trim();
    if (!clean) return;
    const next = [clean, ...recent.filter((r) => r !== clean)].slice(0, 5);
    setRecent(next);
    localStorage.setItem("competex_recent_searches", JSON.stringify(next));
  }

  function navigateToItem(item: SearchSuggestionItem) {
    setCommandOpen(false);
    saveRecent(item.title);
    if (item.kind === "competition") router.push(`/competitions/${item.slug}`);
    else if (item.kind === "organisation") router.push(`/organisations/${item.slug}`);
    else router.push(`/discover?category=${encodeURIComponent(item.slug)}`);
  }

  function submitSearch() {
    setCommandOpen(false);
    saveRecent(query);
    router.push(`/discover?q=${encodeURIComponent(query.trim())}`);
  }

  if (!commandOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start sm:items-center justify-center bg-black/70 backdrop-blur-sm p-0 sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Search COMPETEX"
      onClick={() => setCommandOpen(false)}
    >
      <div
        className="w-full h-full sm:h-auto sm:max-w-2xl bg-surface-1 border-0 sm:border border-border-strong sm:rounded-md overflow-hidden shadow-2xl flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Search Input Header */}
        <div className="flex items-center gap-3 px-4 border-b border-border h-14">
          <Search className="h-5 w-5 text-accent flex-shrink-0" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown") {
                e.preventDefault();
                setActiveIndex((i) => Math.min(results.length - 1, i + 1));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setActiveIndex((i) => Math.max(0, i - 1));
              } else if (e.key === "Enter") {
                e.preventDefault();
                if (results[activeIndex]) navigateToItem(results[activeIndex]);
                else submitSearch();
              }
            }}
            placeholder={t("searchShortcut")}
            className="flex-1 bg-transparent text-base text-fg placeholder:text-fg-subtle focus:outline-none"
          />
          <button
            type="button"
            onClick={() => setCommandOpen(false)}
            aria-label="Close search"
            className="h-10 w-10 inline-flex items-center justify-center rounded-sm text-fg-muted hover:text-fg"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {/* Results body */}
        <div className="flex-1 overflow-y-auto max-h-[75vh] sm:max-h-[420px] p-2 space-y-2">
          {!query.trim() && recent.length > 0 && (
            <div className="px-2 py-1">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-fg-subtle mb-1.5 flex items-center gap-1.5">
                <History className="h-3.5 w-3.5" aria-hidden="true" /> Recent searches
              </p>
              <div className="flex flex-wrap gap-1.5">
                {recent.map((r) => (
                  <button
                    key={r}
                    type="button"
                    onClick={() => setQuery(r)}
                    className="px-2.5 py-1 text-xs rounded-xs bg-surface-2 border border-border text-fg-muted hover:text-fg"
                  >
                    {r}
                  </button>
                ))}
              </div>
            </div>
          )}

          {loading ? (
            <div className="p-4 text-sm text-fg-subtle">Searching Sri Lankan competitions…</div>
          ) : results.length === 0 ? (
            <div className="p-6 text-center space-y-2">
              <p className="text-sm text-fg-muted">No instant matches for &ldquo;{query}&rdquo;.</p>
              <button
                type="button"
                onClick={submitSearch}
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-accent hover:underline"
              >
                Search full catalogue <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          ) : (
            <ul role="listbox" className="space-y-1">
              {results.map((item, idx) => {
                const Icon =
                  item.kind === "competition" ? Trophy : item.kind === "organisation" ? Building2 : Tag;
                const active = idx === activeIndex;
                return (
                  <li key={`${item.kind}-${item.id}`} role="option" aria-selected={active}>
                    <button
                      type="button"
                      onClick={() => navigateToItem(item)}
                      onMouseEnter={() => setActiveIndex(idx)}
                      className={`w-full text-left px-3 py-2.5 rounded-sm flex items-center justify-between gap-3 transition-colors ${
                        active ? "bg-surface-2 text-fg" : "text-fg-muted hover:bg-surface-2/60"
                      }`}
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <Icon className="h-4 w-4 text-accent flex-shrink-0" aria-hidden="true" />
                        <div className="min-w-0">
                          <p className="text-sm font-medium text-fg truncate">{item.title}</p>
                          {item.subtitle && <p className="text-xs text-fg-subtle truncate">{item.subtitle}</p>}
                        </div>
                      </div>
                      <span className="text-[11px] uppercase tracking-wider text-fg-subtle flex-shrink-0">
                        {item.kind}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {/* Footer */}
        <div className="px-4 py-2.5 border-t border-border bg-surface-2/60 flex items-center justify-between text-xs text-fg-subtle">
          <span>
            <strong className="text-fg tabular-nums">{totalMatches}</strong> matching competitions
          </span>
          <button
            type="button"
            onClick={submitSearch}
            className="inline-flex items-center gap-1 font-medium text-accent hover:underline"
          >
            View all results <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
  );
}
