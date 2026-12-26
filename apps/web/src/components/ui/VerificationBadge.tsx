"use client";

import React from "react";
import { BadgeCheck, CheckCircle, UserCheck, AlertCircle, Archive } from "lucide-react";

const BADGE_META: Record<
  string,
  { label: string; tooltip: string; colorVar: string; Icon: React.ComponentType<{ className?: string }> }
> = {
  officially_verified: {
    label: "Officially Verified",
    tooltip: "Confirmed directly against an official organiser source or verified organiser account.",
    colorVar: "var(--trust-verified)",
    Icon: BadgeCheck,
  },
  source_confirmed: {
    label: "Source Confirmed",
    tooltip: "Verified against a credible public announcement with field-level evidence.",
    colorVar: "var(--trust-confirmed)",
    Icon: CheckCircle,
  },
  community_submitted: {
    label: "Community Submitted",
    tooltip: "Submitted by a community member and reviewed; official organiser confirmation pending.",
    colorVar: "var(--trust-community)",
    Icon: UserCheck,
  },
  needs_review: {
    label: "Needs Review",
    tooltip: "Conflicting or incomplete details detected; currently undergoing moderator review.",
    colorVar: "var(--trust-review)",
    Icon: AlertCircle,
  },
  archived: {
    label: "Archived",
    tooltip: "Historical competition record retained for reference.",
    colorVar: "var(--urgency-closed)",
    Icon: Archive,
  },
};

export function VerificationBadge({
  status,
  compact = false,
}: {
  status: string;
  compact?: boolean;
}) {
  const meta = BADGE_META[status] || BADGE_META.needs_review;
  const Icon = meta.Icon;

  return (
    <span
      title={meta.tooltip}
      aria-label={`${meta.label}: ${meta.tooltip}`}
      className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium border"
      style={{
        color: meta.colorVar,
        borderColor: `color-mix(in oklch, ${meta.colorVar} 35%, transparent)`,
        backgroundColor: `color-mix(in oklch, ${meta.colorVar} 11%, transparent)`,
      }}
    >
      <Icon className="h-3.5 w-3.5 flex-shrink-0" aria-hidden="true" />
      {!compact && <span>{meta.label}</span>}
    </span>
  );
}
