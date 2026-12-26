"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Bookmark, Globe, MapPin, Sparkles, ArrowUpRight } from "lucide-react";
import type { CompetitionCardOut } from "@competex/api-client";
import { DeadlineRing } from "@/components/ui/DeadlineRing";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { OrganiserMonogram, CategoryEditorialArt } from "@/components/ui/CategoryArt";
import { EDUCATION_LEVEL_LABELS, formatPrize } from "@/lib/format";
import { api } from "@/lib/api";
import { useApp } from "@/components/providers/AppProviders";

interface CompetitionCardProps {
  competition: CompetitionCardOut;
  variant?: "featured" | "standard" | "urgent";
}

export function CompetitionCard({ competition: c, variant = "standard" }: CompetitionCardProps) {
  const { user } = useApp();
  const [saved, setSaved] = useState(Boolean(c.is_saved));
  const [saving, setSaving] = useState(false);

  const catColor = `var(--${c.category_color || "cat-tech"})`;
  const catBg = `var(--${c.category_color || "cat-tech"}-bg)`;
  const prizeText = formatPrize(c.prize_amount, c.prize_currency, c.prize_summary);

  async function toggleSave(e: React.MouseEvent) {
    e.preventDefault();
    e.stopPropagation();
    if (!user) {
      window.location.href = `/auth?next=${encodeURIComponent(`/competitions/${c.slug}`)}`;
      return;
    }
    setSaving(true);
    try {
      if (saved) {
        await api.unsaveCompetition(c.id);
        setSaved(false);
      } else {
        await api.saveCompetition(c.id);
        setSaved(true);
      }
    } finally {
      setSaving(false);
    }
  }

  const urgentBorder =
    variant === "urgent" && c.is_registration_open
      ? { borderColor: "color-mix(in oklch, var(--urgency-urgent) 45%, var(--border))" }
      : undefined;

  return (
    <article
      className="editorial-card rounded-md overflow-hidden flex flex-col justify-between group"
      style={urgentBorder}
    >
      {variant === "featured" && (
        <div className="relative h-28 w-full border-b border-border">
          <CategoryEditorialArt categorySlug={c.category_slug} seed={c.slug} />
          <div className="absolute top-3 left-3 flex items-center gap-2">
            <span
              className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
              style={{ color: catColor, backgroundColor: "var(--surface-1)", border: "1px solid var(--border)" }}
            >
              {c.category_name}
            </span>
          </div>
          <div className="absolute top-3 right-3">
            <VerificationBadge status={c.verification_status} compact />
          </div>
        </div>
      )}

      <div className="p-4 sm:p-5 flex-1 flex flex-col gap-3">
        {/* Top organiser & verification row */}
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <OrganiserMonogram name={c.organiser.name} size={34} />
            <div className="min-w-0">
              <p className="text-xs font-medium text-fg-muted truncate">{c.organiser.name}</p>
              <div className="flex items-center gap-1.5 text-[11px] text-fg-subtle">
                {c.format === "online" ? (
                  <Globe className="h-3 w-3 flex-shrink-0" aria-hidden="true" />
                ) : (
                  <MapPin className="h-3 w-3 flex-shrink-0" aria-hidden="true" />
                )}
                <span className="truncate capitalize">
                  {c.format}
                  {c.location_text ? ` · ${c.location_text}` : ""}
                </span>
              </div>
            </div>
          </div>
          {variant !== "featured" && <VerificationBadge status={c.verification_status} compact />}
        </div>

        {/* Title (2-line clamp) */}
        <Link href={`/competitions/${c.slug}`} className="block focus:outline-none">
          <h3 className="font-display font-semibold text-base sm:text-[17px] leading-snug text-fg group-hover:text-accent transition-colors line-clamp-2">
            {c.title}
          </h3>
        </Link>

        {/* Recommendation explanation pill when personalized */}
        {c.recommendation_reason && (
          <div className="inline-flex items-center gap-1.5 text-[11px] text-accent bg-surface-2 border border-border rounded-xs px-2 py-1">
            <Sparkles className="h-3 w-3 flex-shrink-0" aria-hidden="true" />
            <span className="truncate">{c.recommendation_reason}</span>
          </div>
        )}

        {/* Meta chips */}
        <div className="flex flex-wrap items-center gap-1.5">
          {variant !== "featured" && (
            <span
              className="rounded-xs px-2 py-0.5 text-[11px] font-medium"
              style={{ color: catColor, backgroundColor: catBg }}
            >
              {c.subcategory_name || c.category_name}
            </span>
          )}
          {(c.education_levels || []).slice(0, 2).map((lvl) => (
            <span
              key={lvl}
              className="rounded-xs px-2 py-0.5 text-[11px] font-medium bg-surface-2 text-fg-muted border border-border"
            >
              {EDUCATION_LEVEL_LABELS[lvl] || lvl}
            </span>
          ))}
        </div>
      </div>

      {/* Footer: Deadline Ring + Prize + Save */}
      <div className="px-4 sm:px-5 py-3.5 border-t border-border bg-surface-1/60 flex items-center justify-between gap-2">
        <DeadlineRing
          urgency={c.urgency}
          secondsRemaining={c.seconds_remaining}
          isOpen={c.is_registration_open}
          deadlineDisplay={c.deadline_display}
          size="sm"
        />

        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-fg-muted tabular-nums text-right max-w-[110px] truncate" title={prizeText}>
            {prizeText}
          </span>
          <button
            type="button"
            onClick={toggleSave}
            disabled={saving}
            aria-label={saved ? `Remove ${c.title} from saved` : `Save ${c.title}`}
            aria-pressed={saved}
            className="h-11 w-11 sm:h-9 sm:w-9 inline-flex items-center justify-center rounded-sm border border-border bg-surface-2 hover:border-border-strong transition-colors"
            style={saved ? { color: "var(--accent)", borderColor: "var(--accent)" } : undefined}
          >
            <Bookmark className="h-4 w-4" fill={saved ? "currentColor" : "none"} aria-hidden="true" />
          </button>
        </div>
      </div>
    </article>
  );
}

export function CompactCompetitionRow({ competition: c }: { competition: CompetitionCardOut }) {
  const catColor = `var(--${c.category_color || "cat-tech"})`;
  const catBg = `var(--${c.category_color || "cat-tech"}-bg)`;

  return (
    <Link
      href={`/competitions/${c.slug}`}
      className="editorial-card rounded-sm px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 group"
    >
      <div className="flex items-center gap-3 min-w-0">
        <OrganiserMonogram name={c.organiser.name} size={36} />
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="font-display font-semibold text-sm sm:text-base text-fg group-hover:text-accent truncate">
              {c.title}
            </h3>
            <VerificationBadge status={c.verification_status} compact />
          </div>
          <div className="flex items-center gap-2 mt-0.5 text-xs text-fg-subtle flex-wrap">
            <span className="truncate">{c.organiser.name}</span>
            <span>·</span>
            <span className="rounded-xs px-1.5 py-0.5 text-[11px] font-medium" style={{ color: catColor, backgroundColor: catBg }}>
              {c.category_name}
            </span>
            <span className="capitalize">{c.format}</span>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between sm:justify-end gap-4 flex-shrink-0">
        <span className="text-xs text-fg-muted tabular-nums hidden md:inline">
          {formatPrize(c.prize_amount, c.prize_currency, c.prize_summary)}
        </span>
        <DeadlineRing
          urgency={c.urgency}
          secondsRemaining={c.seconds_remaining}
          isOpen={c.is_registration_open}
          deadlineDisplay={c.deadline_display}
          size="sm"
        />
        <ArrowUpRight className="h-4 w-4 text-fg-subtle group-hover:text-fg flex-shrink-0" aria-hidden="true" />
      </div>
    </Link>
  );
}
