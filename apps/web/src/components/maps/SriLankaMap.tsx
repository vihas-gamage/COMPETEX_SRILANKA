"use client";

import React from "react";
import type { DistrictOut } from "@competex/api-client";

interface SriLankaMapProps {
  districts: DistrictOut[];
  selectedDistrict?: string;
  onSelectDistrict: (code: string) => void;
}

/**
 * Interactive SVG choropleth tile map of Sri Lanka's 25 authoritative districts,
 * geographically positioned from Jaffna (North) to Matara/Hambantota (South).
 */
const DISTRICT_COORDS: Record<string, { x: number; y: number; short: string }> = {
  "LK-41": { x: 150, y: 26, short: "Jaf" },
  "LK-42": { x: 162, y: 58, short: "Kil" },
  "LK-45": { x: 204, y: 74, short: "Mul" },
  "LK-43": { x: 118, y: 92, short: "Man" },
  "LK-44": { x: 168, y: 102, short: "Vav" },
  "LK-53": { x: 236, y: 122, short: "Tri" },
  "LK-71": { x: 168, y: 146, short: "Anu" },
  "LK-72": { x: 222, y: 168, short: "Pol" },
  "LK-62": { x: 104, y: 174, short: "Put" },
  "LK-51": { x: 274, y: 192, short: "Bat" },
  "LK-61": { x: 138, y: 214, short: "Kur" },
  "LK-22": { x: 192, y: 214, short: "Mtl" },
  "LK-52": { x: 276, y: 244, short: "Amp" },
  "LK-12": { x: 112, y: 258, short: "Gam" },
  "LK-92": { x: 152, y: 262, short: "Keg" },
  "LK-21": { x: 196, y: 256, short: "Kan" },
  "LK-81": { x: 238, y: 278, short: "Bad" },
  "LK-11": { x: 102, y: 298, short: "Col" },
  "LK-23": { x: 196, y: 298, short: "Nuw" },
  "LK-82": { x: 266, y: 312, short: "Mon" },
  "LK-13": { x: 118, y: 338, short: "Kal" },
  "LK-91": { x: 168, y: 336, short: "Rat" },
  "LK-31": { x: 134, y: 382, short: "Gal" },
  "LK-32": { x: 184, y: 392, short: "Mat" },
  "LK-33": { x: 238, y: 374, short: "Ham" },
};

export function SriLankaMap({ districts, selectedDistrict, onSelectDistrict }: SriLankaMapProps) {
  const maxCount = Math.max(1, ...districts.map((d) => d.open_count ?? 0));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <div className="lg:col-span-5 editorial-card rounded-md p-5 flex flex-col items-center">
        <div className="w-full flex items-center justify-between mb-3">
          <h3 className="font-display font-semibold text-sm text-fg">Sri Lanka — 25 Districts</h3>
          <span className="text-[11px] text-fg-subtle">Click a district to filter</span>
        </div>
        <svg viewBox="0 0 360 430" className="w-full max-w-[340px] h-auto" role="img" aria-label="Interactive Sri Lanka 25-district competition map">
          {/* Subtle island silhouette */}
          <path
            d="M 148 12 C 178 16, 206 44, 224 78 C 254 114, 294 176, 304 242 C 308 302, 282 368, 232 404 C 186 420, 128 410, 102 366 C 82 326, 76 266, 84 202 C 92 140, 104 72, 148 12 Z"
            fill="var(--surface-2)"
            stroke="var(--border)"
            strokeWidth="1.5"
          />
          {districts.map((d) => {
            const pos = DISTRICT_COORDS[d.code];
            if (!pos) return null;
            const intensity = (d.open_count ?? 0) / maxCount;
            const isSelected = selectedDistrict === d.code;
            const fill = isSelected
              ? "var(--accent)"
              : `color-mix(in oklch, var(--accent) ${Math.round(14 + intensity * 64)}%, var(--surface-3))`;
            return (
              <g
                key={d.code}
                role="button"
                tabIndex={0}
                aria-label={`${d.name_en} District: ${d.open_count} open competitions`}
                onClick={() => onSelectDistrict(isSelected ? "" : d.code)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelectDistrict(isSelected ? "" : d.code);
                  }
                }}
                className="cursor-pointer focus:outline-none"
              >
                <circle
                  cx={pos.x}
                  cy={pos.y}
                  r={isSelected ? 19 : 16}
                  fill={fill}
                  stroke={isSelected ? "var(--fg)" : "var(--border-strong)"}
                  strokeWidth={isSelected ? 2 : 1}
                />
                <text
                  x={pos.x}
                  y={pos.y - 2}
                  textAnchor="middle"
                  fill="var(--fg)"
                  fontSize="8.5"
                  fontWeight="600"
                >
                  {pos.short}
                </text>
                <text
                  x={pos.x}
                  y={pos.y + 9}
                  textAnchor="middle"
                  fill="var(--fg-muted)"
                  fontSize="8"
                  className="tabular-nums"
                >
                  {d.open_count}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Accessible 25-District Index Grid */}
      <div className="lg:col-span-7 grid grid-cols-2 sm:grid-cols-3 gap-2.5">
        {districts.map((d) => {
          const active = selectedDistrict === d.code;
          return (
            <button
              key={d.code}
              type="button"
              onClick={() => onSelectDistrict(active ? "" : d.code)}
              className={`min-h-[52px] px-3 py-2 rounded-sm border text-left transition-colors flex items-center justify-between gap-2 ${
                active
                  ? "border-accent bg-surface-2 text-fg"
                  : "border-border bg-surface-1 hover:border-border-strong text-fg-muted hover:text-fg"
              }`}
            >
              <div className="min-w-0">
                <p className="text-xs font-semibold text-fg truncate">{d.name_en}</p>
                <p className="text-[10px] text-fg-subtle truncate">{d.name_si}</p>
              </div>
              <span className="px-2 py-0.5 rounded-full text-xs font-semibold tabular-nums bg-surface-2 border border-border text-fg">
                {d.open_count}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
