"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  ExternalLink,
  CalendarPlus,
  Share2,
  Bookmark,
  CheckCircle2,
  XCircle,
  HelpCircle,
  ShieldCheck,
  Clock,
  Users,
  MapPin,
  Trophy,
  FileText,
  History,
  ArrowLeft,
} from "lucide-react";
import type { CompetitionDetailOut, EligibilityCheckOut } from "@competex/api-client";
import { DeadlineRing } from "@/components/ui/DeadlineRing";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { CategoryEditorialArt, OrganiserMonogram } from "@/components/ui/CategoryArt";
import { CompetitionCard } from "@/components/competitions/CompetitionCard";
import {
  EDUCATION_LEVEL_LABELS,
  formatColomboDate,
  formatPrize,
  getGoogleCalendarUrl,
  getWhatsAppShareUrl,
} from "@/lib/format";
import { api, getApiBase } from "@/lib/api";
import { useApp } from "@/components/providers/AppProviders";

export function CompetitionDetailClient({
  competition: c,
  siteUrl,
}: {
  competition: CompetitionDetailOut;
  siteUrl: string;
}) {
  const { user } = useApp();
  const [saved, setSaved] = useState(Boolean(c.is_saved));
  const [applied, setApplied] = useState(false);

  // Interactive "Am I eligible?" checker
  const [eduLevel, setEduLevel] = useState(user?.profile?.education_level || "undergraduate");
  const [alStream, setAlStream] = useState(user?.profile?.al_stream || "science");
  const [age, setAge] = useState(user?.profile?.age ? String(user.profile.age) : "");
  const [eligResult, setEligResult] = useState<EligibilityCheckOut | null>(null);
  const [checkingElig, setCheckingElig] = useState(false);

  const pageUrl = `${siteUrl.replace(/\/$/, "")}/competitions/${c.slug}`;
  const icsUrl = `${getApiBase()}/competitions/${c.slug}/ics`;
  const gcalUrl = getGoogleCalendarUrl(c.title, c.registration_deadline, c.short_description, c.location_text);
  const waUrl = getWhatsAppShareUrl(c.title, c.deadline_display, pageUrl);

  async function onToggleSave() {
    if (!user) {
      window.location.href = `/auth?next=${encodeURIComponent(`/competitions/${c.slug}`)}`;
      return;
    }
    if (saved) {
      await api.unsaveCompetition(c.id);
      setSaved(false);
    } else {
      await api.saveCompetition(c.id);
      setSaved(true);
    }
  }

  async function onMarkApplied() {
    if (!user) {
      window.location.href = `/auth?next=${encodeURIComponent(`/competitions/${c.slug}`)}`;
      return;
    }
    await api.trackCompetition(c.id, "applied");
    setApplied(true);
  }

  async function onCheckEligibility(e: React.FormEvent) {
    e.preventDefault();
    setCheckingElig(true);
    try {
      const res = await api.checkEligibility({
        competition_slug: c.slug,
        education_level: eduLevel || null,
        al_stream: eduLevel === "al" ? alStream : null,
        age: age ? Number(age) : null,
        is_sri_lankan_resident: true,
      });
      setEligResult(res);
    } finally {
      setCheckingElig(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-6 lg:py-10 space-y-10">
      {/* Breadcrumb */}
      <Link href="/discover" className="inline-flex items-center gap-1.5 text-xs font-medium text-fg-muted hover:text-fg">
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        Back to Discover
      </Link>

      {/* Hero Banner / Deterministic Category Art */}
      <div className="rounded-lg border border-border overflow-hidden bg-surface-1">
        <div className="relative h-40 sm:h-52 w-full border-b border-border">
          <CategoryEditorialArt categorySlug={c.category_slug} seed={c.slug} />
          <div className="absolute inset-0 bg-gradient-to-t from-[var(--surface-1)] via-transparent to-transparent" />
          <div className="absolute top-4 left-4 flex flex-wrap items-center gap-2">
            <span className="rounded-full px-3 py-1 text-xs font-semibold bg-surface-1/90 border border-border text-fg">
              {c.category_name}
              {c.subcategory_name ? ` · ${c.subcategory_name}` : ""}
            </span>
            <VerificationBadge status={c.verification_status} />
          </div>
        </div>

        <div className="p-5 sm:p-8 flex flex-col gap-4">
          <div className="flex items-center gap-3">
            <OrganiserMonogram name={c.organiser.name} size={42} />
            <div>
              <Link href={`/organisations/${c.organiser.slug}`} className="text-sm font-semibold text-fg hover:text-accent">
                {c.organiser.name}
              </Link>
              <p className="text-xs text-fg-subtle capitalize">
                {c.organiser.org_type.replace("_", " ")} · Last verified {formatColomboDate(c.last_verified_at, "day")}
              </p>
            </div>
          </div>

          <h1 className="font-display font-bold text-display-lg text-fg">{c.title}</h1>
          <p className="text-base text-fg-muted max-w-3xl leading-relaxed">{c.short_description}</p>
        </div>
      </div>

      {/* Main 12-Col Layout: Details Left (8) + Sticky Registration Panel Right (4) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-8 space-y-8 min-w-0">
          {/* At a Glance Fact Grid */}
          <section className="grid grid-cols-2 sm:grid-cols-4 gap-3" aria-label="At a glance facts">
            <div className="rounded-sm border border-border bg-surface-1 p-4 space-y-1">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-fg-subtle">
                <Trophy className="h-3.5 w-3.5 text-accent" aria-hidden="true" /> Prizes
              </div>
              <p className="text-sm font-semibold text-fg tabular-nums">
                {formatPrize(c.prize_amount, c.prize_currency, c.prize_summary)}
              </p>
            </div>
            <div className="rounded-sm border border-border bg-surface-1 p-4 space-y-1">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-fg-subtle">
                <MapPin className="h-3.5 w-3.5 text-accent" aria-hidden="true" /> Format
              </div>
              <p className="text-sm font-semibold text-fg capitalize">{c.format}</p>
              <p className="text-[11px] text-fg-subtle truncate">{c.location_text || "Sri Lanka"}</p>
            </div>
            <div className="rounded-sm border border-border bg-surface-1 p-4 space-y-1">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-fg-subtle">
                <Users className="h-3.5 w-3.5 text-accent" aria-hidden="true" /> Participation
              </div>
              <p className="text-sm font-semibold text-fg capitalize">
                {c.participation_type}
                {c.team_max ? ` (${c.team_min || 1}–${c.team_max})` : ""}
              </p>
            </div>
            <div className="rounded-sm border border-border bg-surface-1 p-4 space-y-1">
              <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wider text-fg-subtle">
                <Clock className="h-3.5 w-3.5 text-accent" aria-hidden="true" /> Registration Fee
              </div>
              <p className="text-sm font-semibold text-fg tabular-nums">
                {c.is_free === true
                  ? "Free"
                  : c.registration_fee
                    ? formatPrize(c.registration_fee, c.fee_currency)
                    : "Not announced"}
              </p>
            </div>
          </section>

          {/* Full Overview & Rules */}
          <section className="rounded-md border border-border bg-surface-1 p-6 space-y-4">
            <h2 className="font-display font-semibold text-lg text-fg">About This Competition</h2>
            <p className="text-sm sm:text-base text-fg-muted leading-relaxed whitespace-pre-line">{c.description}</p>
            {c.rules_summary && (
              <div className="pt-4 border-t border-border space-y-2">
                <h3 className="font-display font-semibold text-sm text-fg">Rules & Guidelines</h3>
                <p className="text-sm text-fg-muted whitespace-pre-line">{c.rules_summary}</p>
              </div>
            )}
            {(c.documents ?? []).length > 0 && (
              <div className="pt-4 border-t border-border space-y-2">
                <h3 className="font-display font-semibold text-sm text-fg">Official Documents</h3>
                <div className="flex flex-wrap gap-2">
                  {(c.documents ?? []).map((doc) => (
                    <a
                      key={doc.id}
                      href={doc.file_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 px-3 py-2 rounded-xs border border-border bg-surface-2 text-xs font-medium text-fg hover:border-accent"
                    >
                      <FileText className="h-4 w-4 text-accent" aria-hidden="true" />
                      {doc.title}
                    </a>
                  ))}
                </div>
              </div>
            )}
          </section>

          {/* Eligibility & Interactive "Am I Eligible?" Checker (§7.3) */}
          <section className="rounded-md border border-border bg-surface-1 p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-display font-semibold text-lg text-fg">Eligibility & Am I Eligible?</h2>
              <div className="flex flex-wrap gap-1.5">
                {c.education_levels.map((lvl) => (
                  <span key={lvl} className="px-2.5 py-0.5 rounded-xs text-xs bg-surface-2 border border-border text-fg-muted">
                    {EDUCATION_LEVEL_LABELS[lvl] || lvl}
                  </span>
                ))}
              </div>
            </div>
            <p className="text-sm text-fg-muted">{c.eligibility_summary}</p>

            <form onSubmit={onCheckEligibility} className="rounded-sm bg-surface-2/70 border border-border p-4 space-y-3">
              <p className="text-xs font-semibold text-fg">Check your eligibility against structured rules</p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label htmlFor="elig-level" className="block text-[11px] text-fg-subtle mb-1">Education Level</label>
                  <select
                    id="elig-level"
                    value={eduLevel}
                    onChange={(e) => setEduLevel(e.target.value)}
                    className="w-full h-10 px-2.5 rounded-xs border border-border bg-bg text-xs text-fg"
                  >
                    <option value="school">School Student</option>
                    <option value="ol">G.C.E. O/L</option>
                    <option value="al">G.C.E. A/L</option>
                    <option value="undergraduate">Undergraduate</option>
                    <option value="postgraduate">Postgraduate</option>
                    <option value="graduate">Graduate</option>
                    <option value="professional">Professional</option>
                  </select>
                </div>
                {eduLevel === "al" && (
                  <div>
                    <label htmlFor="elig-stream" className="block text-[11px] text-fg-subtle mb-1">A/L Stream</label>
                    <select
                      id="elig-stream"
                      value={alStream}
                      onChange={(e) => setAlStream(e.target.value)}
                      className="w-full h-10 px-2.5 rounded-xs border border-border bg-bg text-xs text-fg"
                    >
                      <option value="science">Science</option>
                      <option value="technology">Technology</option>
                      <option value="commerce">Commerce</option>
                      <option value="arts">Arts</option>
                    </select>
                  </div>
                )}
                <div>
                  <label htmlFor="elig-age" className="block text-[11px] text-fg-subtle mb-1">Age (optional)</label>
                  <input
                    id="elig-age"
                    type="number"
                    min={5}
                    max={99}
                    value={age}
                    onChange={(e) => setAge(e.target.value)}
                    placeholder="e.g. 21"
                    className="w-full h-10 px-2.5 rounded-xs border border-border bg-bg text-xs text-fg"
                  />
                </div>
              </div>
              <button
                type="submit"
                disabled={checkingElig}
                className="h-10 px-4 rounded-xs border border-border-strong bg-surface-1 hover:border-accent text-xs font-semibold text-fg"
              >
                {checkingElig ? "Checking…" : "Check Eligibility"}
              </button>

              {eligResult && (
                <div className="pt-2 space-y-1.5 text-xs">
                  <div className="flex items-center gap-2 font-semibold">
                    {eligResult.status === "eligible" ? (
                      <>
                        <CheckCircle2 className="h-4 w-4 text-urgency-open" aria-hidden="true" />
                        <span className="text-urgency-open">You appear eligible for this competition</span>
                      </>
                    ) : eligResult.status === "not_eligible" ? (
                      <>
                        <XCircle className="h-4 w-4 text-urgency-critical" aria-hidden="true" />
                        <span className="text-urgency-critical">Eligibility restriction does not match</span>
                      </>
                    ) : (
                      <>
                        <HelpCircle className="h-4 w-4 text-urgency-soon" aria-hidden="true" />
                        <span className="text-urgency-soon">Likely eligible — review warnings below</span>
                      </>
                    )}
                  </div>
                  <ul className="list-disc pl-5 text-fg-muted space-y-0.5">
                    {eligResult.reasons.map((r) => <li key={r}>{r}</li>)}
                    {(eligResult.warnings ?? []).map((w) => <li key={w} className="text-urgency-soon">{w}</li>)}
                  </ul>
                </div>
              )}
            </form>
          </section>

          {/* Key Dates Timeline */}
          <section className="rounded-md border border-border bg-surface-1 p-6 space-y-4">
            <h2 className="font-display font-semibold text-lg text-fg">Key Dates (Asia/Colombo)</h2>
            <ol className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                { label: "Registration Opens", val: formatColomboDate(c.registration_start, c.registration_start_precision) },
                { label: "Registration Deadline", val: c.deadline_display },
                { label: "Competition Starts", val: formatColomboDate(c.competition_start, c.competition_start_precision) },
                { label: "Competition / Finale Ends", val: formatColomboDate(c.competition_end, c.competition_end_precision) },
              ].map((step) => (
                <li key={step.label} className="rounded-sm bg-surface-2/60 border border-border p-3.5">
                  <p className="text-[11px] uppercase tracking-wider text-fg-subtle">{step.label}</p>
                  <p className="text-sm font-semibold text-fg mt-1 tabular-nums">{step.val}</p>
                </li>
              ))}
            </ol>
          </section>

          {/* Sources, Field Provenance & Change History (§7.3 & §12) */}
          <section className="rounded-md border border-border bg-surface-1 p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-trust-verified" aria-hidden="true" />
                <h2 className="font-display font-semibold text-lg text-fg">Sources & Provenance</h2>
              </div>
              <VerificationBadge status={c.verification_status} />
            </div>

            <div className="space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-fg-subtle">Supporting Official Sources</h3>
              <ul className="space-y-2">
                {(c.sources ?? []).map((s) => (
                  <li key={s.id} className="flex items-center justify-between gap-2 rounded-xs bg-surface-2 px-3 py-2 text-xs">
                    <div className="min-w-0">
                      <p className="font-medium text-fg truncate">{s.source_name}</p>
                      <a
                        href={s.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-accent hover:underline truncate block"
                      >
                        {s.source_url}
                      </a>
                    </div>
                    <span className="text-[11px] text-fg-subtle flex-shrink-0 tabular-nums">
                      Checked {formatColomboDate(s.last_checked_at, "day")}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            {(c.provenance ?? []).length > 0 && (
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-fg-subtle">Field-Level Evidence</h3>
                <div className="space-y-2">
                  {(c.provenance ?? []).map((p) => (
                    <div key={p.id} className="rounded-xs border border-border bg-bg p-3 text-xs space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-fg capitalize">{p.field_name.replace("_", " ")}</span>
                        <span className="text-[11px] text-fg-subtle tabular-nums">
                          {Math.round(p.confidence * 100)}% confidence
                        </span>
                      </div>
                      <blockquote className="text-fg-muted italic border-l-2 border-accent pl-2.5">
                        &ldquo;{p.evidence_text}&rdquo;
                      </blockquote>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {(c.updates ?? []).length > 0 && (
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-fg-subtle flex items-center gap-1.5">
                  <History className="h-3.5 w-3.5" aria-hidden="true" /> Change History
                </h3>
                <ul className="space-y-1.5 text-xs">
                  {(c.updates ?? []).map((u) => (
                    <li key={u.id} className="flex items-center justify-between gap-3 py-1.5 border-b border-border last:border-0">
                      <span className="text-fg-muted">{u.summary}</span>
                      <span className="text-fg-subtle tabular-nums flex-shrink-0">
                        {formatColomboDate(u.detected_at, "day")}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        </div>

        {/* STICKY REGISTRATION PANEL (§7.3) */}
        <aside className="lg:col-span-4 lg:sticky lg:top-20 space-y-4">
          <div className="rounded-md border border-border-strong bg-surface-1 p-6 space-y-5">
            <div className="flex items-center justify-between">
              <span
                className="px-2.5 py-1 rounded-full text-xs font-semibold capitalize"
                style={{
                  backgroundColor: c.is_registration_open ? "var(--urgency-open-bg)" : "var(--urgency-closed-bg)",
                  color: c.is_registration_open ? "var(--urgency-open)" : "var(--urgency-closed)",
                }}
              >
                {c.is_registration_open ? "Registration Open" : `Registration ${c.computed_status}`}
              </span>
              <span className="text-xs text-fg-subtle tabular-nums">{c.view_count} views</span>
            </div>

            <DeadlineRing
              urgency={c.urgency}
              secondsRemaining={c.seconds_remaining}
              isOpen={c.is_registration_open}
              deadlineDisplay={c.deadline_display}
              size="lg"
            />

            {c.is_registration_open ? (
              <a
                href={c.registration_url || c.official_source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="w-full h-12 rounded-sm cta-gradient text-sm font-semibold inline-flex items-center justify-center gap-2"
              >
                <span>Register on official site</span>
                <ExternalLink className="h-4 w-4" aria-hidden="true" />
              </a>
            ) : (
              <a
                href={c.official_source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="w-full h-12 rounded-sm border border-border bg-surface-2 text-sm font-semibold text-fg-muted inline-flex items-center justify-center gap-2"
              >
                <span>View archived announcement</span>
                <ExternalLink className="h-4 w-4" aria-hidden="true" />
              </a>
            )}

            <p className="text-[11px] text-fg-subtle leading-relaxed">
              Registration happens directly on the official organiser&apos;s website. COMPETEX never collects entry fees or
              handles registration forms on behalf of organisers.
            </p>

            {/* Utility Actions */}
            <div className="grid grid-cols-2 gap-2 pt-2 border-t border-border">
              <button
                type="button"
                onClick={onToggleSave}
                aria-pressed={saved}
                className="h-11 rounded-xs border border-border bg-surface-2 hover:border-border-strong text-xs font-medium text-fg inline-flex items-center justify-center gap-1.5"
              >
                <Bookmark className="h-4 w-4" fill={saved ? "currentColor" : "none"} aria-hidden="true" />
                <span>{saved ? "Saved" : "Save"}</span>
              </button>
              <a
                href={waUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="h-11 rounded-xs border border-border bg-surface-2 hover:border-border-strong text-xs font-medium text-fg inline-flex items-center justify-center gap-1.5"
              >
                <Share2 className="h-4 w-4" aria-hidden="true" />
                <span>WhatsApp</span>
              </a>
              <a
                href={icsUrl}
                className="h-11 rounded-xs border border-border bg-surface-2 hover:border-border-strong text-xs font-medium text-fg inline-flex items-center justify-center gap-1.5"
              >
                <CalendarPlus className="h-4 w-4" aria-hidden="true" />
                <span>Add .ics</span>
              </a>
              <a
                href={gcalUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="h-11 rounded-xs border border-border bg-surface-2 hover:border-border-strong text-xs font-medium text-fg inline-flex items-center justify-center gap-1.5"
              >
                <CalendarPlus className="h-4 w-4" aria-hidden="true" />
                <span>Google Cal</span>
              </a>
            </div>

            <button
              type="button"
              onClick={onMarkApplied}
              className="w-full h-10 rounded-xs border border-border bg-bg hover:border-accent text-xs font-medium text-fg-muted hover:text-fg transition-colors"
            >
              {applied ? "✓ Marked as Applied in My Opportunities" : "Mark as Applied"}
            </button>
          </div>
        </aside>
      </div>

      {/* RELATED COMPETITIONS */}
      {(c.related ?? []).length > 0 && (
        <section className="space-y-4 pt-6 border-t border-border">
          <h2 className="font-display font-bold text-display-md text-fg">Related Competitions</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {(c.related ?? []).map((rel) => (
              <CompetitionCard key={rel.id} competition={rel} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
