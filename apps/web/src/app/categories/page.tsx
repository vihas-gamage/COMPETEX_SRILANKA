import React from "react";
import Link from "next/link";
import type { Metadata } from "next";
import { ArrowRight } from "lucide-react";
import { api } from "@/lib/api";
import type { CategoryOut } from "@competex/api-client";

export const metadata: Metadata = {
  title: "Competition Categories",
  description: "Browse Sri Lankan competitions across Technology, Academic Olympiads, Business & Startups, Creative & Media, and Sports & Esports.",
};

export const dynamic = "force-dynamic";

export default async function CategoriesPage() {
  let categories: CategoryOut[] = [];
  try {
    categories = await api.categories();
  } catch {
    categories = [];
  }

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      <div className="space-y-2 max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-wider text-accent">Taxonomy</p>
        <h1 className="font-display font-bold text-display-lg text-fg">Competition Categories</h1>
        <p className="text-sm text-fg-muted">
          Every competition in Sri Lanka organized by domain and subcategory — with live open counts.
        </p>
      </div>

      <div className="space-y-6">
        {categories.map((cat) => {
          const color = `var(--${cat.color_token})`;
          const bg = `var(--${cat.color_token}-bg)`;
          return (
            <section key={cat.id} className="rounded-md border border-border bg-surface-1 p-6 space-y-5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2.5 flex-wrap">
                    <h2 className="font-display font-bold text-xl text-fg">{cat.name}</h2>
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold tabular-nums" style={{ color, backgroundColor: bg }}>
                      {cat.open_count} open
                    </span>
                  </div>
                  {(cat.name_si || cat.name_ta) && (
                    <p className="text-xs text-fg-subtle">
                      {[cat.name_si, cat.name_ta].filter(Boolean).join(" · ")}
                    </p>
                  )}
                  <p className="text-sm text-fg-muted">{cat.description}</p>
                </div>
                <Link
                  href={`/discover?category=${cat.slug}`}
                  className="h-10 px-4 rounded-xs border border-border-strong bg-surface-2 text-xs font-semibold text-fg hover:border-accent inline-flex items-center gap-1.5 self-start flex-shrink-0"
                >
                  Browse {cat.name} <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>

              {cat.subcategories && cat.subcategories.length > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
                  {cat.subcategories.map((sub) => (
                    <Link
                      key={sub.id}
                      href={`/discover?category=${cat.slug}&subcategory=${sub.slug}`}
                      className="rounded-xs border border-border bg-bg hover:border-border-strong px-3.5 py-2.5 flex items-center justify-between gap-2 text-xs transition-colors"
                    >
                      <span className="font-medium text-fg truncate">{sub.name}</span>
                      <span className="tabular-nums text-fg-subtle">{sub.open_count}</span>
                    </Link>
                  ))}
                </div>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}
