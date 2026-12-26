"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  Search,
  SlidersHorizontal,
  LayoutGrid,
  List,
  Calendar,
  Map as MapIcon,
  X,
  RotateCcw,
} from "lucide-react";
import type { CategoryOut, DistrictOut, PaginatedCompetitionsOut, ProvinceOut } from "@competex/api-client";
import { api } from "@/lib/api";
import { CompetitionCard, CompactCompetitionRow } from "@/components/competitions/CompetitionCard";
import { CalendarView } from "@/components/competitions/CalendarView";
import { SriLankaMap } from "@/components/maps/SriLankaMap";
import { SkeletonCard } from "@/components/ui/SkeletonCard";

type ViewMode = "grid" | "list" | "calendar" | "map";

interface DiscoverClientProps {
  categories: CategoryOut[];
  provinces: ProvinceOut[];
  districts: DistrictOut[];
}

const EDUCATION_OPTIONS = [
  { value: "school", label: "School Students" },
  { value: "ol", label: "G.C.E. O/L" },
  { value: "al", label: "G.C.E. A/L" },
  { value: "undergraduate", label: "University Undergraduates" },
  { value: "postgraduate", label: "Postgraduates (MPhil/PhD)" },
  { value: "graduate", label: "Graduates" },
  { value: "professional", label: "Professionals" },
  { value: "open", label: "Open to Everyone" },
];

export function DiscoverClient({ categories, provinces, districts }: DiscoverClientProps) {
  const router = useRouter();
  const sp = useSearchParams();

  const [q, setQ] = useState(sp.get("q") || "");
  const [category, setCategory] = useState(sp.get("category") || "");
  const [educationLevel, setEducationLevel] = useState(sp.get("education_level") || "");
  const [alStream, setAlStream] = useState(sp.get("al_stream") || "");
  const [province, setProvince] = useState(sp.get("province") || "");
  const [district, setDistrict] = useState(sp.get("district") || "");
  const [format, setFormat] = useState(sp.get("format") || "");
  const [status, setStatus] = useState(sp.get("status") || "open");
  const [hasPrize, setHasPrize] = useState(sp.get("has_prize") === "true");
  const [sort, setSort] = useState(sp.get("sort") || "recommended");
  const [view, setView] = useState<ViewMode>((sp.get("view") as ViewMode) || "grid");
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const [data, setData] = useState<PaginatedCompetitionsOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const syncUrlAndFetch = useCallback(async () => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (category) params.set("category", category);
    if (educationLevel) params.set("education_level", educationLevel);
    if (alStream) params.set("al_stream", alStream);
    if (province) params.set("province", province);
    if (district) params.set("district", district);
    if (format) params.set("format", format);
    if (status) params.set("status", status);
    if (hasPrize) params.set("has_prize", "true");
    if (sort && sort !== "recommended") params.set("sort", sort);
    if (view !== "grid") params.set("view", view);

    const qs = params.toString();
    router.replace(`/discover${qs ? `?${qs}` : ""}`, { scroll: false });

    setLoading(true);
    setError(null);
    try {
      const apiParams = new URLSearchParams(params);
      apiParams.delete("view");
      const res = await api.competitions(apiParams);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load competitions.");
    } finally {
      setLoading(false);
    }
  }, [q, category, educationLevel, alStream, province, district, format, status, hasPrize, sort, view, router]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void syncUrlAndFetch();
    }, 150);
    return () => clearTimeout(timer);
  }, [syncUrlAndFetch]);

  function clearAll() {
    setQ("");
    setCategory("");
    setEducationLevel("");
    setAlStream("");
    setProvince("");
    setDistrict("");
    setFormat("");
    setStatus("open");
    setHasPrize(false);
    setSort("recommended");
  }

  const activeChips: Array<{ label: string; onClear: () => void }> = [];
  if (q.trim()) activeChips.push({ label: `Search: "${q.trim()}"`, onClear: () => setQ("") });
  if (category) activeChips.push({ label: `Category: ${category}`, onClear: () => setCategory("") });
  if (educationLevel) activeChips.push({ label: `Audience: ${educationLevel}`, onClear: () => setEducationLevel("") });
  if (alStream) activeChips.push({ label: `A/L Stream: ${alStream}`, onClear: () => setAlStream("") });
  if (province) activeChips.push({ label: `Province: ${provinces.find((p) => p.code === province)?.name_en || province}`, onClear: () => setProvince("") });
  if (district) activeChips.push({ label: `District: ${districts.find((d) => d.code === district)?.name_en || district}`, onClear: () => setDistrict("") });
  if (format) activeChips.push({ label: `Format: ${format}`, onClear: () => setFormat("") });
  if (status && status !== "open") activeChips.push({ label: `Status: ${status}`, onClear: () => setStatus("open") });
  if (hasPrize) activeChips.push({ label: "Prize available", onClear: () => setHasPrize(false) });

  const filterForm = (
    <div className="space-y-6">
      {/* Status */}
      <div className="space-y-2">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-fg-subtle">Registration Status</h3>
        <div className="grid grid-cols-2 gap-1.5">
          {[
            { value: "open", label: "Open Now" },
            { value: "closing_soon", label: "Closing Soon" },
            { value: "closed", label: "Closed / Archive" },
            { value: "all", label: "All" },
          ].map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => setStatus(opt.value)}
              className={`min-h-[40px] px-2.5 rounded-xs border text-xs font-medium transition-colors ${
                status === opt.value
                  ? "border-accent bg-surface-2 text-fg"
                  : "border-border bg-surface-1 text-fg-muted hover:text-fg"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Categories with live facet counts */}
      <div className="space-y-2">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-fg-subtle">Category</h3>
        <div className="space-y-1">
          <button
            type="button"
            onClick={() => setCategory("")}
            className={`w-full min-h-[38px] px-3 rounded-xs text-left text-xs font-medium flex items-center justify-between ${
              category === "" ? "bg-surface-2 text-fg border border-accent" : "text-fg-muted hover:bg-surface-1"
            }`}
          >
            <span>All Categories</span>
          </button>
          {categories.map((c) => {
            const count = data?.facets?.category?.[c.slug] ?? c.open_count;
            return (
              <button
                key={c.id}
                type="button"
                onClick={() => setCategory(category === c.slug ? "" : c.slug)}
                className={`w-full min-h-[38px] px-3 rounded-xs text-left text-xs font-medium flex items-center justify-between ${
                  category === c.slug
                    ? "bg-surface-2 text-fg border border-accent"
                    : "text-fg-muted hover:bg-surface-1"
                }`}
              >
                <span className="truncate">{c.name}</span>
                <span className="tabular-nums text-[11px] text-fg-subtle">{count}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Audience / Sri Lankan Education Level */}
      <div className="space-y-2">
        <label htmlFor="filter-edu" className="text-xs font-semibold uppercase tracking-wider text-fg-subtle block">
          Eligibility / Education Level
        </label>
        <select
          id="filter-edu"
          value={educationLevel}
          onChange={(e) => setEducationLevel(e.target.value)}
          className="w-full h-11 px-3 rounded-xs border border-border bg-surface-1 text-xs text-fg"
        >
          <option value="">Any level</option>
          {EDUCATION_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        {educationLevel === "al" && (
          <select
            aria-label="A/L Stream"
            value={alStream}
            onChange={(e) => setAlStream(e.target.value)}
            className="w-full h-10 px-3 rounded-xs border border-border bg-surface-1 text-xs text-fg"
          >
            <option value="">Any A/L Stream</option>
            <option value="science">Science / Bio / Maths</option>
            <option value="technology">Technology</option>
            <option value="commerce">Commerce</option>
            <option value="arts">Arts</option>
          </select>
        )}
      </div>

      {/* Format */}
      <div className="space-y-2">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-fg-subtle">Format</h3>
        <div className="grid grid-cols-3 gap-1.5">
          {["online", "physical", "hybrid"].map((f) => (
            <button
              key={f}
              type="button"
              onClick={() => setFormat(format === f ? "" : f)}
              className={`min-h-[38px] rounded-xs border text-xs capitalize font-medium ${
                format === f ? "border-accent bg-surface-2 text-fg" : "border-border bg-surface-1 text-fg-muted"
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {/* Province & District */}
      <div className="space-y-2">
        <label htmlFor="filter-prov" className="text-xs font-semibold uppercase tracking-wider text-fg-subtle block">
          Province & District
        </label>
        <select
          id="filter-prov"
          value={province}
          onChange={(e) => {
            setProvince(e.target.value);
            setDistrict("");
          }}
          className="w-full h-10 px-3 rounded-xs border border-border bg-surface-1 text-xs text-fg"
        >
          <option value="">All 9 Provinces</option>
          {provinces.map((p) => (
            <option key={p.code} value={p.code}>
              {p.name_en} ({p.open_count})
            </option>
          ))}
        </select>
        <select
          aria-label="District"
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          className="w-full h-10 px-3 rounded-xs border border-border bg-surface-1 text-xs text-fg"
        >
          <option value="">All 25 Districts</option>
          {districts
            .filter((d) => !province || d.province_code === province)
            .map((d) => (
              <option key={d.code} value={d.code}>
                {d.name_en} ({d.open_count})
              </option>
            ))}
        </select>
      </div>

      {/* Prize toggle */}
      <label className="flex items-center gap-2.5 text-xs text-fg cursor-pointer min-h-[36px]">
        <input
          type="checkbox"
          checked={hasPrize}
          onChange={(e) => setHasPrize(e.target.checked)}
          className="h-4 w-4 rounded accent-[var(--accent)]"
        />
        <span>Published prizes / awards only</span>
      </label>

      <button
        type="button"
        onClick={clearAll}
        className="w-full min-h-[40px] rounded-xs border border-border bg-surface-2 text-xs font-medium text-fg-muted hover:text-fg inline-flex items-center justify-center gap-1.5"
      >
        <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" /> Reset filters
      </button>
    </div>
  );

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8 lg:py-12 space-y-6">
      {/* Header + Search + Sort + 4-View Switcher */}
      <div className="space-y-4">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div>
            <h1 className="font-display font-bold text-display-lg text-fg">Discover Competitions</h1>
            <p className="text-sm text-fg-muted mt-1">
              <strong className="text-fg tabular-nums">{data?.total_count ?? "…"}</strong> verified opportunities
              matching your filters · Asia/Colombo time
            </p>
          </div>

          {/* 4-View Switcher (§7.3: Grid, List, Calendar, Map) */}
          <div className="inline-flex rounded-sm border border-border bg-surface-1 p-1 self-start" role="tablist" aria-label="Result view mode">
            {[
              { id: "grid" as ViewMode, label: "Grid", Icon: LayoutGrid },
              { id: "list" as ViewMode, label: "List", Icon: List },
              { id: "calendar" as ViewMode, label: "Calendar", Icon: Calendar },
              { id: "map" as ViewMode, label: "Map", Icon: MapIcon },
            ].map(({ id, label, Icon }) => (
              <button
                key={id}
                role="tab"
                type="button"
                aria-selected={view === id}
                onClick={() => setView(id)}
                className={`h-9 px-3 rounded-xs text-xs font-medium inline-flex items-center gap-1.5 transition-colors ${
                  view === id ? "bg-surface-3 text-fg" : "text-fg-muted hover:text-fg"
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{label}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Search + Sort Bar */}
        <div className="flex flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-fg-subtle absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="search"
              aria-label="Search competitions"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search title, organiser, Sinhala/Tamil name, eligibility…"
              className="w-full h-11 pl-10 pr-4 rounded-sm border border-border bg-surface-1 text-sm text-fg placeholder:text-fg-subtle"
            />
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setMobileFiltersOpen(true)}
              className="lg:hidden h-11 px-4 rounded-sm border border-border bg-surface-1 text-sm font-medium text-fg inline-flex items-center gap-2"
            >
              <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
              <span>Filters</span>
            </button>
            <label htmlFor="sort-select" className="sr-only">Sort results</label>
            <select
              id="sort-select"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
              className="h-11 px-3 rounded-sm border border-border bg-surface-1 text-sm text-fg flex-1 sm:flex-none"
            >
              <option value="recommended">Sort: Recommended</option>
              <option value="deadline">Sort: Deadline Approaching</option>
              <option value="newest">Sort: Newest</option>
              <option value="recently_updated">Sort: Recently Verified</option>
              <option value="prize">Sort: Highest Prize</option>
              <option value="alphabetical">Sort: Alphabetical</option>
            </select>
          </div>
        </div>

        {/* Active Removable Filter Chips */}
        {activeChips.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            {activeChips.map((chip) => (
              <button
                key={chip.label}
                type="button"
                onClick={chip.onClear}
                className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium bg-surface-2 border border-border-strong text-fg hover:border-accent"
              >
                <span>{chip.label}</span>
                <X className="h-3.5 w-3.5 text-fg-subtle" aria-hidden="true" />
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Main Content Grid: Desktop Left Filter Rail + Results */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <aside className="hidden lg:block lg:col-span-3 sticky top-20 rounded-md border border-border bg-surface-1 p-5">
          {filterForm}
        </aside>

        <div className="lg:col-span-9 min-w-0">
          {error ? (
            <div className="rounded-md border border-urgency-critical bg-surface-1 p-8 text-center space-y-3">
              <p className="text-sm text-fg font-semibold">Unable to load competitions</p>
              <p className="text-xs text-fg-muted">{error}</p>
              <button
                type="button"
                onClick={() => void syncUrlAndFetch()}
                className="h-10 px-4 rounded-sm cta-gradient text-xs font-semibold"
              >
                Retry
              </button>
            </div>
          ) : loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {Array.from({ length: 6 }).map((_, i) => (
                <SkeletonCard key={i} />
              ))}
            </div>
          ) : view === "map" ? (
            <div className="space-y-6">
              <SriLankaMap
                districts={districts}
                selectedDistrict={district}
                onSelectDistrict={(code) => setDistrict(code)}
              />
              {data && data.items.length > 0 && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {data.items.map((c) => (
                    <CompetitionCard key={c.id} competition={c} />
                  ))}
                </div>
              )}
            </div>
          ) : !data || data.items.length === 0 ? (
            <div className="rounded-md border border-border bg-surface-1 p-10 text-center space-y-3">
              <h2 className="font-display font-semibold text-lg text-fg">No competitions match these filters</h2>
              <p className="text-sm text-fg-muted max-w-md mx-auto">
                Try broadening your status to &ldquo;All&rdquo; to include past 2026 archives, clearing a district filter, or
                submitting a competition you know about.
              </p>
              <div className="flex justify-center gap-3 pt-2">
                <button
                  type="button"
                  onClick={clearAll}
                  className="h-10 px-4 rounded-sm cta-gradient text-xs font-semibold"
                >
                  Clear all filters
                </button>
                <button
                  type="button"
                  onClick={() => setStatus("all")}
                  className="h-10 px-4 rounded-sm border border-border bg-surface-2 text-xs font-medium text-fg"
                >
                  Show all (including closed)
                </button>
              </div>
            </div>
          ) : view === "list" ? (
            <div className="space-y-2.5">
              {data.items.map((c) => (
                <CompactCompetitionRow key={c.id} competition={c} />
              ))}
            </div>
          ) : view === "calendar" ? (
            <CalendarView items={data.items} />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {data.items.map((c) => (
                <CompetitionCard
                  key={c.id}
                  competition={c}
                  variant={c.computed_status === "closing_soon" ? "urgent" : "standard"}
                />
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Mobile Bottom Filter Sheet (§7.3) */}
      {mobileFiltersOpen && (
        <div
          className="fixed inset-0 z-50 lg:hidden bg-black/70 backdrop-blur-sm flex items-end"
          role="dialog"
          aria-modal="true"
          aria-label="Filter competitions"
          onClick={() => setMobileFiltersOpen(false)}
        >
          <div
            className="w-full max-h-[85vh] bg-surface-1 border-t border-border-strong rounded-t-lg flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <h2 className="font-display font-semibold text-base text-fg">Filter Competitions</h2>
              <button
                type="button"
                onClick={() => setMobileFiltersOpen(false)}
                aria-label="Close filters"
                className="h-10 w-10 inline-flex items-center justify-center rounded-sm text-fg-muted"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
            <div className="p-5 overflow-y-auto flex-1">{filterForm}</div>
            <div className="p-4 border-t border-border bg-surface-1">
              <button
                type="button"
                onClick={() => setMobileFiltersOpen(false)}
                className="w-full h-12 rounded-sm cta-gradient text-sm font-semibold"
              >
                Show {data?.total_count ?? 0} results
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
