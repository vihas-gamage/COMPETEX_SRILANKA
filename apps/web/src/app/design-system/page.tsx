"use client";

import React from "react";
import { DeadlineRing } from "@/components/ui/DeadlineRing";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { CategoryEditorialArt, OrganiserMonogram } from "@/components/ui/CategoryArt";
import { SkeletonCard } from "@/components/ui/SkeletonCard";

export default function DesignSystemPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8 py-12 space-y-12">
      <header className="space-y-2 border-b border-border pb-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-accent">Design System Gallery · M2</p>
        <h1 className="font-display font-bold text-display-lg text-fg">Editorial Precision</h1>
        <p className="text-sm text-fg-muted max-w-2xl">
          OKLCH dark-first and warm off-white light tokens, coherent deadline urgency rings, trust badges, and
          deterministic category art — zero raw hex values in components.
        </p>
      </header>

      {/* Surface Elevation Steps */}
      <section className="space-y-4">
        <h2 className="font-display font-semibold text-lg text-fg">Surface Elevation & Borders</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            { name: "bg", cls: "bg-bg" },
            { name: "surface-1", cls: "bg-surface-1" },
            { name: "surface-2", cls: "bg-surface-2" },
            { name: "surface-3", cls: "bg-surface-3" },
          ].map((s) => (
            <div key={s.name} className={`${s.cls} rounded-md border border-border p-6 space-y-2`}>
              <p className="font-mono text-xs text-fg">--{s.name}</p>
              <p className="text-xs text-fg-muted">WCAG AA body copy</p>
            </div>
          ))}
        </div>
      </section>

      {/* Deadline Ring Urgency Scale */}
      <section className="space-y-4">
        <h2 className="font-display font-semibold text-lg text-fg">Coherent Deadline Urgency Scale</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="rounded-sm border border-border bg-surface-1 p-4">
            <DeadlineRing urgency="open" secondsRemaining={25 * 86400} isOpen deadlineDisplay="by 05 Jan 2027" size="md" />
          </div>
          <div className="rounded-sm border border-border bg-surface-1 p-4">
            <DeadlineRing urgency="soon" secondsRemaining={9 * 86400} isOpen deadlineDisplay="by 20 Dec 2026" size="md" />
          </div>
          <div className="rounded-sm border border-border bg-surface-1 p-4">
            <DeadlineRing urgency="urgent" secondsRemaining={2 * 86400 + 14400} isOpen deadlineDisplay="by 14 Dec 2026" size="md" />
          </div>
          <div className="rounded-sm border border-border bg-surface-1 p-4">
            <DeadlineRing urgency="critical" secondsRemaining={14 * 3600} isOpen deadlineDisplay="by 12 Dec 2026" size="md" />
          </div>
          <div className="rounded-sm border border-border bg-surface-1 p-4">
            <DeadlineRing urgency="closed" secondsRemaining={0} isOpen={false} deadlineDisplay="by 31 Aug 2026" size="md" />
          </div>
        </div>
      </section>

      {/* Verification Trust Badges */}
      <section className="space-y-4">
        <h2 className="font-display font-semibold text-lg text-fg">Trust & Verification Badges</h2>
        <div className="flex flex-wrap gap-3">
          <VerificationBadge status="officially_verified" />
          <VerificationBadge status="source_confirmed" />
          <VerificationBadge status="community_submitted" />
          <VerificationBadge status="needs_review" />
          <VerificationBadge status="archived" />
        </div>
      </section>

      {/* Deterministic Category Art & Monograms */}
      <section className="space-y-4">
        <h2 className="font-display font-semibold text-lg text-fg">Deterministic Category Art & Organiser Monograms</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          {["technology", "academic", "business", "creative", "sports"].map((slug) => (
            <div key={slug} className="rounded-md border border-border overflow-hidden bg-surface-1">
              <div className="h-24">
                <CategoryEditorialArt categorySlug={slug} seed={`demo-${slug}`} />
              </div>
              <div className="p-3 flex items-center gap-2">
                <OrganiserMonogram name={`Sri Lanka ${slug}`} size={30} />
                <span className="text-xs font-medium capitalize text-fg">{slug}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Skeleton Loader */}
      <section className="space-y-4">
        <h2 className="font-display font-semibold text-lg text-fg">Layout-Matched Skeleton Loader</h2>
        <div className="max-w-sm">
          <SkeletonCard />
        </div>
      </section>
    </div>
  );
}
