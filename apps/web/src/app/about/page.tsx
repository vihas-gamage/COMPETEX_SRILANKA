import React from "react";
import type { Metadata } from "next";
import { ShieldCheck, Clock, Globe, Lock, FileSearch } from "lucide-react";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { getI18nCoverageReport } from "@/i18n/messages";

export const metadata: Metadata = {
  title: "About & Trust Framework",
  description: "How COMPETEX Sri Lanka verifies competitions, tracks Asia/Colombo deadlines, enforces provenance, and complies with Sri Lanka's PDPA.",
};

export default function AboutPage() {
  const coverage = getI18nCoverageReport();

  return (
    <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8 py-12 space-y-12">
      <header className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-accent">Trust & Methodology</p>
        <h1 className="font-display font-bold text-display-lg text-fg">
          Built on verifiable truth, never guesswork.
        </h1>
        <p className="text-base text-fg-muted leading-relaxed">
          COMPETEX Sri Lanka solves a genuine problem for Sri Lankan school students, undergraduates, graduates and
          entrepreneurs: competitions are scattered across 70+ university portals, IEEE branches, ministries, and social
          media posters — and opportunities frequently expire before students ever hear about them.
        </p>
      </header>

      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {[
          {
            Icon: FileSearch,
            title: "Field-Level Evidence Provenance",
            body: "Every published deadline, prize, and eligibility rule traces back to a source URL and literal evidence span. Unknown dates are honestly displayed as 'Not announced'.",
          },
          {
            Icon: Clock,
            title: "Asia/Colombo (UTC+05:30) Deadlines",
            body: "Date-only deadlines close at 23:59:59 Colombo time without inventing clock times. Expired competitions are structurally excluded from Open, Closing Soon, and Reminders.",
          },
          {
            Icon: Globe,
            title: "Ethical, Legal Collection",
            body: "CompetexBot/1.0 respects robots.txt, rate limits, and conditional ETags. We never scrape behind logins, CAPTCHAs, Facebook, Instagram, or LinkedIn.",
          },
          {
            Icon: Lock,
            title: "Sri Lanka PDPA No. 9 of 2022",
            body: "Minimal user profile data, transparent explanations for every field, one-click email unsubscribe, and self-service account erasure.",
          },
        ].map(({ Icon, title, body }) => (
          <div key={title} className="rounded-md border border-border bg-surface-1 p-5 space-y-2">
            <Icon className="h-5 w-5 text-accent" aria-hidden="true" />
            <h2 className="font-display font-semibold text-base text-fg">{title}</h2>
            <p className="text-sm text-fg-muted leading-relaxed">{body}</p>
          </div>
        ))}
      </section>

      <section className="rounded-md border border-border bg-surface-1 p-6 space-y-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-trust-verified" aria-hidden="true" />
          <h2 className="font-display font-semibold text-lg text-fg">Verification Levels</h2>
        </div>
        <div className="space-y-3 text-sm">
          {[
            { status: "officially_verified", desc: "Confirmed directly by a verified organiser account or official institutional source." },
            { status: "source_confirmed", desc: "Published on a verified Sri Lankan source with literal evidence spans validated." },
            { status: "community_submitted", desc: "Submitted via link or poster by a community member and reviewed by a moderator." },
            { status: "needs_review", desc: "Conflicting source deadlines or low extraction confidence — held for human review." },
          ].map((row) => (
            <div key={row.status} className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 py-2 border-b border-border last:border-0">
              <div className="w-44 flex-shrink-0">
                <VerificationBadge status={row.status} />
              </div>
              <p className="text-fg-muted">{row.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-md border border-border bg-surface-1 p-6 space-y-3">
        <h2 className="font-display font-semibold text-lg text-fg">Trilingual UI Coverage (EN / සිංහල / தமிழ்)</h2>
        <div className="grid grid-cols-3 gap-3 text-center">
          {(["en", "si", "ta"] as const).map((loc) => (
            <div key={loc} className="rounded-sm bg-surface-2 border border-border p-3">
              <p className="text-xs uppercase font-semibold text-fg-subtle">{loc.toUpperCase()}</p>
              <p className="font-display font-bold text-xl text-fg tabular-nums mt-1">{coverage[loc].percent}%</p>
              <p className="text-[11px] text-fg-subtle tabular-nums">
                {coverage[loc].translated}/{coverage[loc].total} keys
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
