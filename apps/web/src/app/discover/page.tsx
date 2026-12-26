import React, { Suspense } from "react";
import type { Metadata } from "next";
import { api } from "@/lib/api";
import { DiscoverClient } from "@/components/discover/DiscoverClient";
import type { CategoryOut, DistrictOut, ProvinceOut } from "@competex/api-client";

export const metadata: Metadata = {
  title: "Discover Competitions Across Sri Lanka",
  description:
    "Search and filter verified Sri Lankan competitions by category, education level (O/L, A/L, Undergraduate, Graduate), district, online/physical format, and closing deadlines.",
};

export const dynamic = "force-dynamic";

export default async function DiscoverPage() {
  let categories: CategoryOut[] = [];
  let provinces: ProvinceOut[] = [];
  let districts: DistrictOut[] = [];

  try {
    [categories, provinces, districts] = await Promise.all([
      api.categories(),
      api.provinces(),
      api.districts(),
    ]);
  } catch {
    // fallback empty
  }

  return (
    <Suspense fallback={<div className="mx-auto max-w-7xl px-4 py-12 text-fg-muted">Loading discovery feed…</div>}>
      <DiscoverClient categories={categories} provinces={provinces} districts={districts} />
    </Suspense>
  );
}
