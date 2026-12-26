import React from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { api } from "@/lib/api";
import { CompetitionDetailClient } from "@/components/competitions/CompetitionDetailClient";

export const dynamic = "force-dynamic";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  try {
    const c = await api.detail(slug);
    const statusLabel = c.is_registration_open ? `Open (${c.deadline_display})` : `Closed (${c.deadline_display})`;
    const desc = `${c.organiser.name} · ${c.category_name} · ${statusLabel}. ${c.short_description}`;
    return {
      title: c.title,
      description: desc,
      alternates: { canonical: `${SITE_URL}/competitions/${c.slug}` },
      openGraph: {
        type: "article",
        url: `${SITE_URL}/competitions/${c.slug}`,
        siteName: "COMPETEX Sri Lanka",
        title: `${c.title} — ${statusLabel}`,
        description: desc,
      },
      twitter: {
        card: "summary_large_image",
        title: `${c.title} — COMPETEX Sri Lanka`,
        description: desc,
      },
    };
  } catch {
    return { title: "Competition Not Found" };
  }
}

export default async function CompetitionDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  try {
    const competition = await api.detail(slug);
    return <CompetitionDetailClient competition={competition} siteUrl={SITE_URL} />;
  } catch {
    notFound();
  }
}
