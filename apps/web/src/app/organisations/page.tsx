import React from "react";
import Link from "next/link";
import type { Metadata } from "next";
import { Globe } from "lucide-react";
import { api } from "@/lib/api";
import { OrganiserMonogram } from "@/components/ui/CategoryArt";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import type { OrganisationSummaryOut } from "@competex/api-client";

export const metadata: Metadata = {
  title: "Sri Lankan Competition Organisers",
  description: "Universities, student societies, IEEE chapters, olympiad foundations, ministries and corporate organisers across Sri Lanka.",
};

export const dynamic = "force-dynamic";

export default async function OrganisationsPage() {
  let orgs: OrganisationSummaryOut[] = [];
  try {
    orgs = await api.organisations();
  } catch {
    orgs = [];
  }

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div className="space-y-2 max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-wider text-accent">Directory</p>
          <h1 className="font-display font-bold text-display-lg text-fg">Organisations & Host Bodies</h1>
          <p className="text-sm text-fg-muted">
            Sri Lankan universities, IEEE branches, national olympiad councils, ministries, and community hosts tracked by COMPETEX.
          </p>
        </div>
        <Link href="/organiser" className="h-11 px-5 rounded-sm cta-gradient text-sm font-semibold inline-flex items-center self-start">
          Register as Organiser
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {orgs.map((org) => (
          <Link
            key={org.id}
            href={`/organisations/${org.slug}`}
            className="editorial-card rounded-md p-5 flex flex-col justify-between gap-4 group"
          >
            <div className="flex items-start gap-3">
              <OrganiserMonogram name={org.name} size={42} />
              <div className="min-w-0 flex-1">
                <h2 className="font-display font-semibold text-base text-fg group-hover:text-accent truncate">
                  {org.name}
                </h2>
                <p className="text-xs text-fg-subtle capitalize">{org.org_type.replace("_", " ")}</p>
              </div>
            </div>
            <div className="flex items-center justify-between gap-2 pt-3 border-t border-border text-xs">
              <span className="text-fg-muted tabular-nums">{org.open_competitions_count} open competitions</span>
              {org.verification_status === "verified" ? (
                <VerificationBadge status="officially_verified" compact />
              ) : (
                <span className="inline-flex items-center gap-1 text-fg-subtle">
                  <Globe className="h-3.5 w-3.5" aria-hidden="true" /> Tracked host
                </span>
              )}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
