import React from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ExternalLink, ArrowLeft } from "lucide-react";
import { api } from "@/lib/api";
import { OrganiserMonogram } from "@/components/ui/CategoryArt";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { CompetitionCard } from "@/components/competitions/CompetitionCard";

export const dynamic = "force-dynamic";

export default async function OrganisationDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  try {
    const org = await api.organisation(slug);
    return (
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        <Link href="/organisations" className="inline-flex items-center gap-1.5 text-xs font-medium text-fg-muted hover:text-fg">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> All organisations
        </Link>

        <div className="rounded-lg border border-border bg-surface-1 p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <OrganiserMonogram name={org.name} size={56} />
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h1 className="font-display font-bold text-2xl sm:text-3xl text-fg">{org.name}</h1>
                {org.verification_status === "verified" && <VerificationBadge status="officially_verified" />}
              </div>
              <p className="text-xs text-fg-subtle capitalize">
                {org.org_type.replace("_", " ")} · {org.open_competitions_count} currently open competitions
              </p>
              {org.description && <p className="text-sm text-fg-muted max-w-2xl pt-1">{org.description}</p>}
            </div>
          </div>

          {org.website_url && (
            <a
              href={org.website_url}
              target="_blank"
              rel="noopener noreferrer"
              className="h-11 px-4 rounded-sm border border-border-strong bg-surface-2 hover:border-accent text-xs font-semibold text-fg inline-flex items-center gap-1.5 self-start"
            >
              Official website <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          )}
        </div>

        <section className="space-y-4">
          <h2 className="font-display font-semibold text-lg text-fg">Competitions by {org.name}</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {(org.competitions ?? []).map((c) => (
              <CompetitionCard key={c.id} competition={c} />
            ))}
          </div>
        </section>
      </div>
    );
  } catch {
    notFound();
  }
}
