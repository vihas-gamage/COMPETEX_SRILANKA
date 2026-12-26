"use client";

import React from "react";
import Link from "next/link";
import { Calendar as CalendarIcon, ArrowUpRight } from "lucide-react";
import type { CompetitionCardOut } from "@competex/api-client";
import { DeadlineRing } from "@/components/ui/DeadlineRing";
import { formatColomboDate } from "@/lib/format";

export function CalendarView({ items }: { items: CompetitionCardOut[] }) {
  // Group dated competitions by Asia/Colombo Month-Year
  const groups = new Map<string, CompetitionCardOut[]>();
  const undated: CompetitionCardOut[] = [];

  const sorted = [...items].sort((a, b) => {
    const ta = a.registration_deadline ? new Date(a.registration_deadline).getTime() : Number.MAX_SAFE_INTEGER;
    const tb = b.registration_deadline ? new Date(b.registration_deadline).getTime() : Number.MAX_SAFE_INTEGER;
    return ta - tb;
  });

  for (const c of sorted) {
    if (!c.registration_deadline) {
      undated.push(c);
      continue;
    }
    const label = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Colombo",
      month: "long",
      year: "numeric",
    }).format(new Date(c.registration_deadline));
    const arr = groups.get(label) || [];
    arr.push(c);
    groups.set(label, arr);
  }

  return (
    <div className="space-y-8">
      {Array.from(groups.entries()).map(([monthLabel, comps]) => (
        <section key={monthLabel} className="space-y-3">
          <div className="flex items-center gap-2 border-b border-border pb-2">
            <CalendarIcon className="h-4 w-4 text-accent" aria-hidden="true" />
            <h3 className="font-display font-semibold text-base text-fg">{monthLabel}</h3>
            <span className="text-xs text-fg-subtle tabular-nums">({comps.length})</span>
          </div>
          <div className="space-y-2.5">
            {comps.map((c) => (
              <Link
                key={c.id}
                href={`/competitions/${c.slug}`}
                className="editorial-card rounded-sm p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 group"
              >
                <div className="flex items-start gap-4 min-w-0">
                  <div className="w-16 flex-shrink-0 rounded-xs bg-surface-2 border border-border p-2 text-center">
                    <p className="text-[10px] uppercase tracking-wider text-fg-subtle">Closes</p>
                    <p className="text-xs font-semibold text-fg tabular-nums">
                      {formatColomboDate(c.registration_deadline, "day").slice(0, 6)}
                    </p>
                  </div>
                  <div className="min-w-0">
                    <h4 className="font-display font-semibold text-sm sm:text-base text-fg group-hover:text-accent">
                      {c.title}
                    </h4>
                    <p className="text-xs text-fg-muted mt-0.5">
                      {c.organiser.name} · {c.category_name} · <span className="capitalize">{c.format}</span>
                    </p>
                  </div>
                </div>
                <div className="flex items-center justify-between sm:justify-end gap-3">
                  <DeadlineRing
                    urgency={c.urgency}
                    secondsRemaining={c.seconds_remaining}
                    isOpen={c.is_registration_open}
                    deadlineDisplay={c.deadline_display}
                  />
                  <ArrowUpRight className="h-4 w-4 text-fg-subtle group-hover:text-fg" aria-hidden="true" />
                </div>
              </Link>
            ))}
          </div>
        </section>
      ))}

      {undated.length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center gap-2 border-b border-border pb-2">
            <CalendarIcon className="h-4 w-4 text-fg-subtle" aria-hidden="true" />
            <h3 className="font-display font-semibold text-base text-fg">Deadlines Not Yet Announced</h3>
            <span className="text-xs text-fg-subtle tabular-nums">({undated.length})</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {undated.map((c) => (
              <Link
                key={c.id}
                href={`/competitions/${c.slug}`}
                className="editorial-card rounded-sm p-4 flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <h4 className="font-display font-semibold text-sm text-fg truncate">{c.title}</h4>
                  <p className="text-xs text-fg-subtle truncate">{c.organiser.name}</p>
                </div>
                <span className="text-xs text-fg-muted flex-shrink-0">Date TBA</span>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
