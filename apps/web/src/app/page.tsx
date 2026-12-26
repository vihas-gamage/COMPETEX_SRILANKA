import React from "react";
import { api } from "@/lib/api";
import { HomeClient } from "@/components/home/HomeClient";
import type { CategoryOut, CompetitionCardOut, OrganisationSummaryOut, StatsOut } from "@competex/api-client";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  let stats: StatsOut | null = null;
  let featured: CompetitionCardOut[] = [];
  let closingSoon: CompetitionCardOut[] = [];
  let recent: CompetitionCardOut[] = [];
  let categories: CategoryOut[] = [];
  let organisations: OrganisationSummaryOut[] = [];

  try {
    [stats, featured, closingSoon, recent, categories, organisations] = await Promise.all([
      api.stats(),
      api.featured(),
      api.closingSoon(),
      api.recent(),
      api.categories(),
      api.organisations(),
    ]);
  } catch {
    // Graceful empty render if backend is unreachable during static checks
  }

  return (
    <HomeClient
      stats={stats}
      featured={featured}
      closingSoon={closingSoon}
      recent={recent}
      categories={categories}
      organisations={organisations}
    />
  );
}
