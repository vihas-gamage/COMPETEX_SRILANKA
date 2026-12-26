"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ShieldCheck,
  Radio,
  GitMerge,
  BarChart3,
  CheckCircle,
  XCircle,
  Play,
  FileSearch,
  Building2,
  ClipboardList,
} from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { apiFetch, ApiError } from "@/lib/api";
import { useApp } from "@/components/providers/AppProviders";

interface ReviewTaskItem {
  id: string;
  task_type: string;
  status: string;
  source_url: string | null;
  raw_source_text: string | null;
  proposed_payload: Record<string, unknown>;
  evidence_map: Record<string, string>;
  confidence: number;
  reason: string;
  created_at: string;
}

interface SourceItem {
  id: string;
  external_id: string | null;
  name: string;
  url: string;
  discovery_method: string;
  robots_allows: string;
  status: string;
  health_score: number;
  consecutive_failures: number;
  is_enabled: boolean;
}

interface AnalyticsData {
  totals: Record<string, number>;
  status_breakdown: Array<{ status: string; count: number }>;
  category_breakdown: Array<{ category: string; count: number }>;
  discovery: { total_jobs: number; success_rate: number; dedupe_candidates: number; dedupe_merged: number };
  most_viewed: Array<{ slug: string; title: string; views: number }>;
}

interface AdminOrgItem {
  id: string;
  name: string;
  org_type: string;
  website_url: string | null;
  verification_status: string;
  is_suspended: boolean;
}

interface EvalReport {
  macro_f1?: number;
  total_cases?: number;
  fields?: Record<string, { precision: number; recall: number; f1: number }>;
}

export default function AdminDashboardPage() {
  const { user } = useApp();
  const [tab, setTab] = useState<"analytics" | "review" | "sources" | "organisations" | "evals">("analytics");
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [reviews, setReviews] = useState<ReviewTaskItem[]>([]);
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [orgs, setOrgs] = useState<AdminOrgItem[]>([]);
  const [evalReport, setEvalReport] = useState<EvalReport | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string | null>(null);
  const [runningSourceId, setRunningSourceId] = useState<string | null>(null);

  const isAuthorized = Boolean(user?.roles?.some((r) => r === "admin" || r === "reviewer"));

  async function refreshAll() {
    const [an, rv, sr, og, ev] = await Promise.all([
      apiFetch<AnalyticsData>("/admin/analytics"),
      apiFetch<ReviewTaskItem[]>("/admin/review-queue?status=pending"),
      apiFetch<SourceItem[]>("/admin/sources"),
      apiFetch<AdminOrgItem[]>("/admin/organisations"),
      apiFetch<EvalReport>("/admin/evals/latest"),
    ]);
    setAnalytics(an);
    setReviews(rv);
    setSources(sr);
    setOrgs(og);
    setEvalReport(ev);
  }

  useEffect(() => {
    if (isAuthorized) {
      void refreshAll();
    }
  }, [isAuthorized]);

  async function decideTask(id: string, decision: "approve" | "reject", level = "source_confirmed") {
    try {
      const res = await apiFetch<{ status: string; competition_slug: string | null }>(`/admin/review-tasks/${id}/decide`, {
        method: "POST",
        body: JSON.stringify({ decision, verification_level: level }),
      });
      setBannerMsg(
        decision === "approve"
          ? `Approved task and published competition (${res.competition_slug || "updated"}).`
          : "Rejected review task.",
      );
      await refreshAll();
    } catch (e) {
      setBannerMsg(e instanceof ApiError ? e.message : "Action failed");
    }
  }

  async function runSource(id: string) {
    setRunningSourceId(id);
    try {
      const stats = await apiFetch<{ http_status: number; items_scanned: number; competitions_detected: number }>(
        `/admin/sources/${id}/run`,
        { method: "POST" },
      );
      setBannerMsg(
        `Collector finished (HTTP ${stats.http_status ?? "ERR"}): scanned ${stats.items_scanned} item(s), detected ${stats.competitions_detected}.`,
      );
      await refreshAll();
    } finally {
      setRunningSourceId(null);
    }
  }

  async function verifyOrg(id: string) {
    await apiFetch(`/admin/organisations/${id}/verify`, { method: "POST" });
    setBannerMsg("Organisation verified.");
    await refreshAll();
  }

  if (!user || !isAuthorized) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center space-y-4">
        <ShieldCheck className="h-10 w-10 text-accent mx-auto" aria-hidden="true" />
        <h1 className="font-display font-bold text-2xl text-fg">Administrator Access Required</h1>
        <p className="text-sm text-fg-muted">
          Sign in with an admin or reviewer account to moderate AI extractions, manage sources, verify organisations, and view live analytics.
        </p>
        <Link href="/auth" className="inline-flex h-11 px-6 rounded-sm cta-gradient text-sm font-semibold items-center">
          Sign In
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 border-b border-border pb-5">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-accent">Admin & Intelligence Console</p>
          <h1 className="font-display font-bold text-display-md text-fg">COMPETEX Operations</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            { id: "analytics" as const, label: "Analytics", Icon: BarChart3 },
            { id: "review" as const, label: `Review Queue (${reviews.length})`, Icon: FileSearch },
            { id: "sources" as const, label: `Sources (${sources.length})`, Icon: Radio },
            { id: "organisations" as const, label: "Organisations", Icon: Building2 },
            { id: "evals" as const, label: "AI Evals", Icon: ClipboardList },
          ].map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`h-10 px-3.5 rounded-xs text-xs font-semibold inline-flex items-center gap-1.5 ${
                tab === id ? "bg-surface-2 text-fg border border-accent" : "border border-border bg-surface-1 text-fg-muted"
              }`}
            >
              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              {label}
            </button>
          ))}
        </div>
      </header>

      {bannerMsg && (
        <div className="rounded-sm border border-accent bg-surface-1 px-4 py-3 text-xs text-fg flex items-center justify-between">
          <span>{bannerMsg}</span>
          <button type="button" onClick={() => setBannerMsg(null)} className="text-fg-subtle hover:text-fg">Dismiss</button>
        </div>
      )}

      {/* ANALYTICS TAB (Real DB Charts) */}
      {tab === "analytics" && analytics && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            {[
              { label: "Total Competitions", val: analytics.totals.competitions },
              { label: "Active Open", val: analytics.totals.active_open },
              { label: "Closing Soon", val: analytics.totals.closing_soon },
              { label: "Verified Sources", val: analytics.totals.verified_sources },
              { label: "Pending Reviews", val: analytics.totals.pending_reviews },
            ].map((k) => (
              <div key={k.label} className="rounded-sm border border-border bg-surface-1 p-4">
                <p className="text-xs text-fg-subtle">{k.label}</p>
                <p className="font-display font-bold text-2xl text-fg tabular-nums mt-1">{k.val}</p>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-md border border-border bg-surface-1 p-5 space-y-3">
              <h2 className="font-display font-semibold text-sm text-fg">Competitions by Category (Live DB)</h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.category_breakdown}>
                    <XAxis dataKey="category" stroke="var(--fg-subtle)" fontSize={11} />
                    <YAxis stroke="var(--fg-subtle)" fontSize={11} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "var(--surface-2)", border: "1px solid var(--border)", color: "var(--fg)" }}
                    />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      {analytics.category_breakdown.map((_, idx) => (
                        <Cell key={idx} fill="var(--accent)" />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-md border border-border bg-surface-1 p-5 space-y-3">
              <h2 className="font-display font-semibold text-sm text-fg">Discovery & Deduplication Telemetry</h2>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-xs bg-surface-2 p-3">
                  <p className="text-fg-subtle">Discovery Success Rate</p>
                  <p className="font-display font-bold text-xl text-urgency-open tabular-nums mt-1">
                    {Math.round(analytics.discovery.success_rate * 100)}%
                  </p>
                </div>
                <div className="rounded-xs bg-surface-2 p-3">
                  <p className="text-fg-subtle">Merged Duplicates</p>
                  <p className="font-display font-bold text-xl text-fg tabular-nums mt-1 flex items-center gap-1.5">
                    <GitMerge className="h-4 w-4 text-accent" aria-hidden="true" />
                    {analytics.discovery.dedupe_merged}
                  </p>
                </div>
              </div>
              <div className="pt-3 border-t border-border space-y-2">
                <p className="text-xs font-semibold text-fg-subtle">Most Viewed Competitions</p>
                {analytics.most_viewed.map((mv) => (
                  <div key={mv.slug} className="flex items-center justify-between text-xs">
                    <Link href={`/competitions/${mv.slug}`} className="text-fg hover:text-accent truncate">
                      {mv.title}
                    </Link>
                    <span className="tabular-nums text-fg-subtle">{mv.views} views</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* AI EXTRACTION & COMMUNITY REVIEW QUEUE (Side-by-Side Evidence View) */}
      {tab === "review" && (
        <div className="space-y-4">
          {reviews.length === 0 ? (
            <div className="rounded-md border border-border bg-surface-1 p-8 text-center text-sm text-fg-muted">
              Review queue is clear. Run a source collector or submit a poster to see side-by-side evidence moderation.
            </div>
          ) : (
            reviews.map((task) => (
              <div key={task.id} className="rounded-md border border-border-strong bg-surface-1 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                  <div>
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-accent">{task.task_type}</span>
                    <p className="text-xs text-fg-muted">{task.reason}</p>
                  </div>
                  <span className="text-xs font-semibold tabular-nums px-2.5 py-1 rounded-full bg-surface-2 border border-border">
                    Confidence: {Math.round(task.confidence * 100)}%
                  </span>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-xs bg-bg border border-border p-3.5 space-y-1.5">
                    <p className="font-semibold text-fg-subtle uppercase text-[10px]">Original Source Text</p>
                    <p className="text-fg-muted whitespace-pre-line max-h-48 overflow-y-auto">
                      {task.raw_source_text || "No raw snapshot text captured."}
                    </p>
                    {task.source_url && (
                      <a href={task.source_url} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline block pt-1 truncate">
                        {task.source_url}
                      </a>
                    )}
                  </div>
                  <div className="rounded-xs bg-bg border border-border p-3.5 space-y-2">
                    <p className="font-semibold text-fg-subtle uppercase text-[10px]">Extracted Evidence Spans</p>
                    {Object.keys(task.evidence_map || {}).length === 0 ? (
                      <p className="text-fg-subtle">No literal evidence spans matched.</p>
                    ) : (
                      Object.entries(task.evidence_map).map(([k, v]) => (
                        <div key={k} className="border-l-2 border-accent pl-2">
                          <span className="font-semibold text-fg capitalize">{k}: </span>
                          <span className="text-fg-muted">&ldquo;{v}&rdquo;</span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => decideTask(task.id, "approve", "source_confirmed")}
                    className="h-10 px-4 rounded-xs cta-gradient text-xs font-semibold inline-flex items-center gap-1.5"
                  >
                    <CheckCircle className="h-4 w-4" aria-hidden="true" /> Approve & Publish
                  </button>
                  <button
                    type="button"
                    onClick={() => decideTask(task.id, "approve", "officially_verified")}
                    className="h-10 px-4 rounded-xs border border-urgency-open text-urgency-open text-xs font-semibold inline-flex items-center gap-1.5"
                  >
                    <ShieldCheck className="h-4 w-4" aria-hidden="true" /> Approve as Officially Verified
                  </button>
                  <button
                    type="button"
                    onClick={() => decideTask(task.id, "reject")}
                    className="h-10 px-4 rounded-xs border border-urgency-critical/60 text-urgency-critical text-xs font-semibold inline-flex items-center gap-1.5"
                  >
                    <XCircle className="h-4 w-4" aria-hidden="true" /> Reject
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* SOURCE REGISTRY & HEALTH */}
      {tab === "sources" && (
        <div className="rounded-md border border-border bg-surface-1 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border bg-surface-2 text-fg-subtle uppercase text-[10px]">
              <tr>
                <th className="p-3">Source</th>
                <th className="p-3">Method</th>
                <th className="p-3">Robots</th>
                <th className="p-3">Status</th>
                <th className="p-3">Health</th>
                <th className="p-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {sources.map((s) => (
                <tr key={s.id} className="hover:bg-surface-2/40">
                  <td className="p-3">
                    <p className="font-semibold text-fg">{s.name}</p>
                    <p className="text-fg-subtle truncate max-w-xs">{s.url}</p>
                  </td>
                  <td className="p-3 uppercase font-mono text-[11px]">{s.discovery_method}</td>
                  <td className="p-3">{s.robots_allows}</td>
                  <td className="p-3 capitalize">{s.status}</td>
                  <td className="p-3 tabular-nums">{Math.round(s.health_score * 100)}%</td>
                  <td className="p-3 text-right">
                    <button
                      type="button"
                      disabled={runningSourceId === s.id}
                      onClick={() => runSource(s.id)}
                      className="h-8 px-3 rounded-xs border border-border-strong bg-bg hover:border-accent text-xs font-medium text-fg inline-flex items-center gap-1"
                    >
                      <Play className="h-3 w-3 text-accent" aria-hidden="true" />
                      {runningSourceId === s.id ? "Running…" : "Run Now"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* ORGANISATION VERIFICATION */}
      {tab === "organisations" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {orgs.map((o) => (
            <div key={o.id} className="rounded-sm border border-border bg-surface-1 p-4 flex items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-fg truncate">{o.name}</p>
                <p className="text-xs text-fg-subtle capitalize">
                  {o.org_type.replace("_", " ")} · Status: <strong className="text-fg">{o.verification_status}</strong>
                </p>
              </div>
              {o.verification_status !== "verified" && (
                <button
                  type="button"
                  onClick={() => verifyOrg(o.id)}
                  className="h-9 px-3 rounded-xs cta-gradient text-xs font-semibold flex-shrink-0"
                >
                  Verify Org
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {/* EXTRACTION EVAL SCOREBOARD */}
      {tab === "evals" && evalReport && (
        <div className="rounded-md border border-border bg-surface-1 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-display font-semibold text-lg text-fg">Golden Set Extraction Accuracy</h2>
              <p className="text-xs text-fg-muted">{evalReport.total_cases} benchmark announcements (real + synthetic multilingual)</p>
            </div>
            <div className="text-right">
              <p className="text-xs text-fg-subtle">Macro F1</p>
              <p className="font-display font-bold text-3xl text-urgency-open tabular-nums">
                {evalReport.macro_f1 !== undefined ? `${(evalReport.macro_f1 * 100).toFixed(1)}%` : "N/A"}
              </p>
            </div>
          </div>
          {evalReport.fields && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
              {Object.entries(evalReport.fields).map(([field, sc]) => (
                <div key={field} className="rounded-xs border border-border bg-bg p-3.5 text-xs space-y-1">
                  <p className="font-semibold text-fg">{field}</p>
                  <p className="text-fg-muted tabular-nums">
                    P: {(sc.precision * 100).toFixed(0)}% · R: {(sc.recall * 100).toFixed(0)}% · F1: {(sc.f1 * 100).toFixed(1)}%
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
