"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Search,
  ArrowRight,
  Clock,
  Sparkles,
  Cpu,
  GraduationCap,
  Briefcase,
  Palette,
  Trophy,
  Building2,
  ShieldCheck,
  Radio,
} from "lucide-react";
import type { CategoryOut, CompetitionCardOut, OrganisationSummaryOut, StatsOut } from "@competex/api-client";
import { CompetitionCard } from "@/components/competitions/CompetitionCard";
import { OrganiserMonogram } from "@/components/ui/CategoryArt";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { useApp } from "@/components/providers/AppProviders";
import { apiFetch } from "@/lib/api";
import { formatRelativeMinutes } from "@/lib/format";

interface HomeClientProps {
  stats: StatsOut | null;
  featured: CompetitionCardOut[];
  closingSoon: CompetitionCardOut[];
  recent: CompetitionCardOut[];
  categories: CategoryOut[];
  organisations: OrganisationSummaryOut[];
}

const CAT_ICON: Record<string, React.ComponentType<{ className?: string; style?: React.CSSProperties }>> = {
  technology: Cpu,
  academic: GraduationCap,
  business: Briefcase,
  creative: Palette,
  sports: Trophy,
};

export function HomeClient({
  stats,
  featured,
  closingSoon,
  recent,
  categories,
  organisations,
}: HomeClientProps) {
  const router = useRouter();
  const { t, user } = useApp();
  const [heroQuery, setHeroQuery] = useState("");
  const [forYou, setForYou] = useState<CompetitionCardOut[]>([]);

  useEffect(() => {
    if (!user) {
      setForYou([]);
      return;
    }
    apiFetch<CompetitionCardOut[]>("/users/me/recommendations")
      .then((res) => setForYou(res.slice(0, 3)))
      .catch(() => setForYou([]));
  }, [user]);

  function onHeroSearch(e: React.FormEvent) {
    e.preventDefault();
    router.push(`/discover${heroQuery.trim() ? `?q=${encodeURIComponent(heroQuery.trim())}` : ""}`);
  }

  return (
    <div className="space-y-16 lg:space-y-24">
      {/* HERO SECTION */}
      <section className="relative border-b border-border overflow-hidden">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0"
          style={{
            background:
              "radial-gradient(ellipse 70% 55% at 50% -10%, oklch(0.64 0.21 268 / 0.14), transparent 72%)",
          }}
        />
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 pt-12 pb-14 lg:pt-20 lg:pb-20">
          <div className="max-w-3xl space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-border bg-surface-1 px-3 py-1 text-xs font-medium text-fg-muted">
              <Radio className="h-3.5 w-3.5 text-urgency-open" aria-hidden="true" />
              <span>Sri Lanka Competition Intelligence · Asia/Colombo (UTC+05:30)</span>
            </div>

            <h1 className="font-display font-bold text-display-xl text-fg">
              {t("heroHeadline")}
            </h1>

            <p className="text-base sm:text-lg text-fg-muted leading-relaxed max-w-2xl">
              {t("heroSubtitle")}
            </p>

            {/* Primary Live Search Bar */}
            <form onSubmit={onHeroSearch} className="pt-2">
              <div className="flex flex-col sm:flex-row gap-2.5 max-w-2xl">
                <label htmlFor="hero-search-input" className="sr-only">
                  Search Sri Lankan competitions
                </label>
                <div className="relative flex-1">
                  <Search className="h-5 w-5 text-fg-subtle absolute left-3.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
                  <input
                    id="hero-search-input"
                    type="search"
                    value={heroQuery}
                    onChange={(e) => setHeroQuery(e.target.value)}
                    placeholder={t("heroSearchPlaceholder")}
                    className="w-full h-12 pl-11 pr-4 rounded-sm border border-border-strong bg-surface-1 text-sm sm:text-base text-fg placeholder:text-fg-subtle"
                  />
                </div>
                <button
                  type="submit"
                  className="h-12 px-6 rounded-sm cta-gradient text-sm font-semibold inline-flex items-center justify-center gap-2 flex-shrink-0"
                >
                  <span>{t("ctaExplore")}</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-fg-subtle">
                <span>Quick filters:</span>
                {[
                  { label: "A/L Students", href: "/discover?education_level=al&status=open" },
                  { label: "Undergraduates", href: "/discover?education_level=undergraduate&status=open" },
                  { label: "AI & Hackathons", href: "/discover?category=technology&status=open" },
                  { label: "Olympiads", href: "/discover?category=academic&status=open" },
                  { label: "Online Only", href: "/discover?format=online&status=open" },
                ].map((chip) => (
                  <Link
                    key={chip.label}
                    href={chip.href}
                    className="px-2.5 py-1 rounded-xs bg-surface-1 border border-border hover:border-border-strong text-fg-muted hover:text-fg transition-colors"
                  >
                    {chip.label}
                  </Link>
                ))}
              </div>
            </form>
          </div>

          {/* REAL DATABASE STATISTICS STRIP (never fake numbers!) */}
          {stats && (
            <div className="mt-12 pt-8 border-t border-border">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {[
                  { label: t("statOpenNow"), value: stats.open_now, accent: "var(--urgency-open)" },
                  { label: t("statClosingSoon"), value: stats.closing_soon, accent: "var(--urgency-urgent)" },
                  { label: t("statPublished"), value: stats.total_published, accent: "var(--fg)" },
                  { label: t("statSources"), value: stats.verified_sources, accent: "var(--accent)" },
                ].map((s) => (
                  <div key={s.label} className="rounded-sm border border-border bg-surface-1 p-4">
                    <p
                      className="font-display font-bold text-2xl sm:text-3xl tabular-nums"
                      style={{ color: s.accent }}
                    >
                      {s.value}
                    </p>
                    <p className="text-xs text-fg-muted mt-1">{s.label}</p>
                  </div>
                ))}
              </div>
              <p className="mt-3 text-[11px] text-fg-subtle flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-urgency-open" aria-hidden="true" />
                Live database counts · updated {formatRelativeMinutes(stats.updated_at)} · expired listings excluded from open counts
              </p>
            </div>
          )}
        </div>
      </section>

      {/* CLOSING SOON HORIZONTAL STRIP */}
      {closingSoon.length > 0 && (
        <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-5">
          <div className="flex items-end justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-urgency-urgent mb-1">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Deadlines approaching</span>
              </div>
              <h2 className="font-display font-bold text-display-md text-fg">{t("sectionClosingSoon")}</h2>
            </div>
            <Link
              href="/discover?status=closing_soon&sort=deadline"
              className="text-sm font-medium text-accent hover:underline inline-flex items-center gap-1 flex-shrink-0"
            >
              View all <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {closingSoon.slice(0, 6).map((c) => (
              <CompetitionCard key={c.id} competition={c} variant="urgent" />
            ))}
          </div>
        </section>
      )}

      {/* FOR YOU (Signed-in personalised recommendations with explanations) */}
      {forYou.length > 0 && (
        <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-5">
          <div className="flex items-end justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-accent mb-1">
                <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Personalised for you</span>
              </div>
              <h2 className="font-display font-bold text-display-md text-fg">Recommended Opportunities</h2>
            </div>
            <Link href="/dashboard" className="text-sm font-medium text-accent hover:underline inline-flex items-center gap-1">
              My Opportunities <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {forYou.map((c) => (
              <CompetitionCard key={c.id} competition={c} variant="standard" />
            ))}
          </div>
        </section>
      )}

      {/* FEATURED OPEN COMPETITIONS */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-fg-subtle mb-1">Editor&apos;s Picks</p>
            <h2 className="font-display font-bold text-display-md text-fg">{t("sectionFeatured")}</h2>
          </div>
          <Link href="/discover?status=open" className="text-sm font-medium text-accent hover:underline inline-flex items-center gap-1">
            Browse all open <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {featured.map((c) => (
            <CompetitionCard key={c.id} competition={c} variant="featured" />
          ))}
        </div>
      </section>

      {/* EXPLORE CATEGORIES BENTO GRID */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-fg-subtle mb-1">Every Discipline</p>
            <h2 className="font-display font-bold text-display-md text-fg">{t("sectionCategories")}</h2>
          </div>
          <Link href="/categories" className="text-sm font-medium text-accent hover:underline inline-flex items-center gap-1">
            All subcategories <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {categories.map((cat) => {
            const Icon = CAT_ICON[cat.slug] || Trophy;
            const color = `var(--${cat.color_token})`;
            const bg = `var(--${cat.color_token}-bg)`;
            return (
              <Link
                key={cat.id}
                href={`/discover?category=${cat.slug}`}
                className="editorial-card rounded-md p-5 flex flex-col justify-between gap-4 group"
              >
                <div className="flex items-center justify-between">
                  <span
                    className="h-10 w-10 rounded-sm flex items-center justify-center"
                    style={{ color, backgroundColor: bg }}
                  >
                    <Icon className="h-5 w-5" />
                  </span>
                  <span className="text-xs font-semibold tabular-nums text-fg-muted px-2 py-0.5 rounded-full bg-surface-2 border border-border">
                    {cat.open_count} open
                  </span>
                </div>
                <div>
                  <h3 className="font-display font-semibold text-base text-fg group-hover:text-accent transition-colors">
                    {cat.name}
                  </h3>
                  <p className="text-xs text-fg-subtle mt-1 line-clamp-2">{cat.description}</p>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {/* RECENTLY DISCOVERED */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-fg-subtle mb-1">Fresh from Sources</p>
            <h2 className="font-display font-bold text-display-md text-fg">{t("sectionRecent")}</h2>
          </div>
          <Link href="/discover?sort=newest" className="text-sm font-medium text-accent hover:underline inline-flex items-center gap-1">
            See latest <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {recent.slice(0, 6).map((c) => (
            <CompetitionCard key={c.id} competition={c} variant="standard" />
          ))}
        </div>
      </section>

      {/* ACTIVE SRI LANKAN ORGANISERS */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-fg-subtle mb-1">Institutions & Societies</p>
            <h2 className="font-display font-bold text-display-md text-fg">{t("sectionOrganisations")}</h2>
          </div>
          <Link href="/organisations" className="text-sm font-medium text-accent hover:underline inline-flex items-center gap-1">
            All organisations <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {organisations.slice(0, 8).map((org) => (
            <Link
              key={org.id}
              href={`/organisations/${org.slug}`}
              className="editorial-card rounded-sm p-4 flex items-center gap-3 group"
            >
              <OrganiserMonogram name={org.name} size={40} />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold text-fg group-hover:text-accent truncate">{org.name}</p>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-[11px] text-fg-subtle tabular-nums">
                    {org.open_competitions_count} open
                  </span>
                  {org.verification_status === "verified" && (
                    <VerificationBadge status="officially_verified" compact />
                  )}
                </div>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* POSTER / ORGANISER CTA BANNER */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="rounded-lg border border-border-strong bg-surface-1 p-6 sm:p-10 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-accent">
              <Building2 className="h-4 w-4" aria-hidden="true" />
              <span>Saw a competition poster on WhatsApp or Instagram?</span>
            </div>
            <h2 className="font-display font-bold text-display-md text-fg">
              Help every Sri Lankan student find it before the deadline.
            </h2>
            <p className="text-sm text-fg-muted">
              Upload a competition poster or share an official link. Our extraction engine structures the dates and
              eligibility, and our moderators verify it with source evidence.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 flex-shrink-0">
            <Link
              href="/submit"
              className="h-11 px-5 rounded-sm cta-gradient text-sm font-semibold inline-flex items-center gap-2"
            >
              Submit Poster / Link <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              href="/organiser"
              className="h-11 px-5 rounded-sm border border-border-strong bg-surface-2 hover:bg-surface-3 text-sm font-semibold text-fg inline-flex items-center"
            >
              Organiser Portal
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
