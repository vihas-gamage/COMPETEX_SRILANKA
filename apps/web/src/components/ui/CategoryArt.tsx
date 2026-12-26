import React from "react";
import { getOrganiserMonogram } from "@/lib/format";

const CAT_COLORS: Record<string, string> = {
  technology: "var(--cat-tech)",
  academic: "var(--cat-academic)",
  business: "var(--cat-business)",
  creative: "var(--cat-creative)",
  sports: "var(--cat-sports)",
};

export function OrganiserMonogram({ name, size = 36 }: { name: string; size?: number }) {
  const initials = getOrganiserMonogram(name);
  let hash = 0;
  for (let i = 0; i < name.length; i += 1) hash = (hash * 31 + name.charCodeAt(i)) % 5;
  const palette = ["var(--cat-tech)", "var(--cat-academic)", "var(--cat-business)", "var(--cat-creative)", "var(--cat-sports)"];
  const color = palette[Math.abs(hash) % palette.length];

  return (
    <div
      aria-hidden="true"
      className="flex items-center justify-center rounded-sm font-display font-bold tracking-tight border flex-shrink-0"
      style={{
        width: size,
        height: size,
        fontSize: Math.round(size * 0.36),
        color,
        backgroundColor: `color-mix(in oklch, ${color} 13%, var(--surface-2))`,
        borderColor: `color-mix(in oklch, ${color} 28%, var(--border))`,
      }}
    >
      {initials}
    </div>
  );
}

/**
 * Deterministic abstract editorial SVG art when no official competition banner exists.
 * Never displays random stock photos or fabricated logos (§2.1 & §7.3).
 */
export function CategoryEditorialArt({ categorySlug, seed }: { categorySlug: string; seed: string }) {
  const accent = CAT_COLORS[categorySlug] || "var(--accent)";
  let h = 0;
  for (let i = 0; i < seed.length; i += 1) h = (h * 33 + seed.charCodeAt(i)) % 360;
  const offset = (h % 40) - 20;

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ backgroundColor: "var(--surface-2)" }}
      aria-hidden="true"
    >
      <svg
        className="w-full h-full"
        viewBox="0 0 800 260"
        preserveAspectRatio="xMidYMid slice"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <pattern id={`grid-${h}`} width="32" height="32" patternUnits="userSpaceOnUse">
            <path d="M 32 0 L 0 0 0 32" fill="none" stroke="var(--border)" strokeWidth="0.6" opacity="0.45" />
          </pattern>
          <radialGradient id={`glow-${h}`} cx="78%" cy="30%" r="65%">
            <stop offset="0%" stopColor={accent} stopOpacity="0.28" />
            <stop offset="100%" stopColor={accent} stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect width="800" height="260" fill={`url(#grid-${h})`} />
        <rect width="800" height="260" fill={`url(#glow-${h})`} />
        <circle cx={620 + offset} cy={80} r="110" fill="none" stroke={accent} strokeWidth="1" opacity="0.35" />
        <circle cx={620 + offset} cy={80} r="64" fill="none" stroke={accent} strokeWidth="1" opacity="0.55" />
        <path
          d={`M 0 ${210 + offset / 2} Q 260 ${140 - offset} 520 ${185 + offset / 2} T 800 130`}
          fill="none"
          stroke={accent}
          strokeWidth="1.25"
          opacity="0.4"
        />
      </svg>
    </div>
  );
}
