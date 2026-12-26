"use client";

import React from "react";
import { Clock, AlertTriangle, CheckCircle2, Ban } from "lucide-react";
import { formatTimeRemaining } from "@/lib/format";

interface DeadlineRingProps {
  urgency: string; // open | soon | urgent | critical | closed | unknown
  secondsRemaining: number | null | undefined;
  isOpen: boolean;
  deadlineDisplay: string;
  size?: "sm" | "md" | "lg";
}

const URGENCY_COLORS: Record<string, { stroke: string; text: string; bg: string }> = {
  open: { stroke: "var(--urgency-open)", text: "var(--urgency-open)", bg: "var(--urgency-open-bg)" },
  soon: { stroke: "var(--urgency-soon)", text: "var(--urgency-soon)", bg: "var(--urgency-soon-bg)" },
  urgent: { stroke: "var(--urgency-urgent)", text: "var(--urgency-urgent)", bg: "var(--urgency-urgent-bg)" },
  critical: { stroke: "var(--urgency-critical)", text: "var(--urgency-critical)", bg: "var(--urgency-critical-bg)" },
  closed: { stroke: "var(--urgency-closed)", text: "var(--urgency-closed)", bg: "var(--urgency-closed-bg)" },
  unknown: { stroke: "var(--fg-subtle)", text: "var(--fg-muted)", bg: "var(--surface-2)" },
};

export function DeadlineRing({
  urgency,
  secondsRemaining,
  isOpen,
  deadlineDisplay,
  size = "sm",
}: DeadlineRingProps) {
  const palette = URGENCY_COLORS[urgency] || URGENCY_COLORS.unknown;
  const dims = size === "lg" ? 44 : size === "md" ? 34 : 26;
  const strokeWidth = size === "lg" ? 3.5 : 2.8;
  const r = (dims - strokeWidth * 2) / 2;
  const circ = 2 * Math.PI * r;

  // Map remaining window over a 30-day visual arc
  let fraction = 0.72;
  if (!isOpen) fraction = 0;
  else if (secondsRemaining === null || secondsRemaining === undefined) fraction = 0.5;
  else fraction = Math.max(0.06, Math.min(1, secondsRemaining / (30 * 86400)));

  const dashOffset = circ * (1 - fraction);
  const label = formatTimeRemaining(secondsRemaining, isOpen);
  const ariaLabel = isOpen
    ? `Registration open, ${label}, closes ${deadlineDisplay} Asia/Colombo`
    : `Registration closed (${deadlineDisplay})`;

  return (
    <div
      className="inline-flex items-center gap-2"
      role="status"
      aria-label={ariaLabel}
    >
      <div className="relative flex-shrink-0" style={{ width: dims, height: dims }}>
        <svg width={dims} height={dims} viewBox={`0 0 ${dims} ${dims}`} aria-hidden="true">
          <circle
            cx={dims / 2}
            cy={dims / 2}
            r={r}
            fill="none"
            stroke="var(--border)"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={dims / 2}
            cy={dims / 2}
            r={r}
            fill="none"
            stroke={palette.stroke}
            strokeWidth={strokeWidth}
            strokeDasharray={circ}
            strokeDashoffset={dashOffset}
            strokeLinecap="round"
            transform={`rotate(-90 ${dims / 2} ${dims / 2})`}
          />
        </svg>
        <span className="absolute inset-0 flex items-center justify-center">
          {urgency === "critical" && isOpen ? (
            <span
              className="h-2 w-2 rounded-full animate-pulse-slow"
              style={{ backgroundColor: palette.stroke }}
            />
          ) : !isOpen ? (
            <Ban className="h-3 w-3" style={{ color: palette.stroke }} aria-hidden="true" />
          ) : urgency === "urgent" || urgency === "soon" ? (
            <AlertTriangle className="h-3 w-3" style={{ color: palette.stroke }} aria-hidden="true" />
          ) : urgency === "open" ? (
            <CheckCircle2 className="h-3 w-3" style={{ color: palette.stroke }} aria-hidden="true" />
          ) : (
            <Clock className="h-3 w-3" style={{ color: palette.stroke }} aria-hidden="true" />
          )}
        </span>
      </div>
      <div className="min-w-0 leading-tight">
        <div
          className={`text-xs font-semibold tabular-nums ${!isOpen ? "line-through" : ""}`}
          style={{ color: palette.text }}
        >
          {label}
        </div>
        <div className="text-[11px] text-fg-subtle truncate tabular-nums">{deadlineDisplay}</div>
      </div>
    </div>
  );
}
