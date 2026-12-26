"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Bookmark,
  Bell,
  Sparkles,
  CheckCircle2,
  Clock,
  Settings,
  LogOut,
  Trash2,
} from "lucide-react";
import type { CompetitionCardOut, DistrictOut, NotificationOut } from "@competex/api-client";
import { api, apiFetch } from "@/lib/api";
import { useApp } from "@/components/providers/AppProviders";
import { CompetitionCard } from "@/components/competitions/CompetitionCard";

interface DashboardData {
  saved: CompetitionCardOut[];
  closing_soon: CompetitionCardOut[];
  recently_viewed: CompetitionCardOut[];
  applied: CompetitionCardOut[];
  completed: CompetitionCardOut[];
  recommended: CompetitionCardOut[];
}

export default function DashboardPage() {
  const router = useRouter();
  const { user, refreshUser, setUser } = useApp();
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [notifs, setNotifs] = useState<NotificationOut[]>([]);
  const [districts, setDistricts] = useState<DistrictOut[]>([]);
  const [tab, setTab] = useState<"saved" | "recommended" | "notifications" | "profile">("saved");

  // Profile & 3-step onboarding state
  const [edu, setEdu] = useState("undergraduate");
  const [alStream, setAlStream] = useState("science");
  const [districtCode, setDistrictCode] = useState("LK-11");
  const [interests, setInterests] = useState<string[]>(["technology"]);
  const [emailEnabled, setEmailEnabled] = useState(true);
  const [remind7d, setRemind7d] = useState(true);
  const [remind1d, setRemind1d] = useState(true);
  const [saveMsg, setSaveMsg] = useState("");

  useEffect(() => {
    api.districts().then(setDistricts).catch(() => {});
  }, []);

  useEffect(() => {
    if (!user) return;
    if (user.profile) {
      if (user.profile.education_level) setEdu(user.profile.education_level);
      if (user.profile.al_stream) setAlStream(user.profile.al_stream);
      if (user.profile.district_code) setDistrictCode(user.profile.district_code);
      if (user.profile.interest_category_slugs?.length) setInterests(user.profile.interest_category_slugs);
    }
    if (user.notification_preferences) {
      setEmailEnabled(Boolean(user.notification_preferences.email_enabled));
      setRemind7d(Boolean(user.notification_preferences.remind_7_days));
      setRemind1d(Boolean(user.notification_preferences.remind_1_day));
    }
    apiFetch<DashboardData>("/users/me/dashboard").then(setDash).catch(() => {});
    apiFetch<NotificationOut[]>("/notifications").then(setNotifs).catch(() => {});
  }, [user]);

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/users/me/profile", {
      method: "PUT",
      body: JSON.stringify({
        education_level: edu,
        al_stream: edu === "al" ? alStream : null,
        district_code: districtCode || null,
        interest_category_slugs: interests,
        onboarding_completed: true,
      }),
    });
    await apiFetch("/notifications/preferences", {
      method: "PUT",
      body: JSON.stringify({
        email_enabled: emailEnabled,
        in_app_enabled: true,
        push_enabled: false,
        digest_frequency: "weekly",
        remind_7_days: remind7d,
        remind_1_day: remind1d,
        alert_deadline_extension: true,
        alert_new_matches: true,
        quiet_hours_start_colombo: 22,
        quiet_hours_end_colombo: 7,
      }),
    });
    await refreshUser();
    const freshDash = await apiFetch<DashboardData>("/users/me/dashboard");
    setDash(freshDash);
    setSaveMsg("Profile & notification preferences updated — recommendations refreshed!");
  }

  async function onLogout() {
    await api.logout();
    setUser(null);
    router.push("/");
  }

  async function onEraseAccount() {
    if (!window.confirm("Erase your account and personal profile data under PDPA No. 9 of 2022?")) return;
    await apiFetch("/users/me", { method: "DELETE" });
    setUser(null);
    router.push("/");
  }

  if (!user) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center space-y-4">
        <h1 className="font-display font-bold text-2xl text-fg">Sign in to access My Opportunities</h1>
        <p className="text-sm text-fg-muted">
          Track saved competitions, closing-soon reminders, applied challenges, and personalised recommendations.
        </p>
        <Link href="/auth" className="inline-flex h-11 px-6 rounded-sm cta-gradient text-sm font-semibold items-center">
          Sign In / Register
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border pb-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-accent">My Opportunities</p>
          <h1 className="font-display font-bold text-display-md text-fg">Welcome back, {user.full_name}</h1>
          <p className="text-xs text-fg-subtle mt-1">{user.email} · Roles: {user.roles.join(", ")}</p>
        </div>
        <button
          type="button"
          onClick={onLogout}
          className="h-10 px-4 rounded-xs border border-border bg-surface-1 hover:border-border-strong text-xs font-medium text-fg-muted hover:text-fg inline-flex items-center gap-1.5 self-start"
        >
          <LogOut className="h-3.5 w-3.5" aria-hidden="true" /> Sign Out
        </button>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: "Saved", val: dash?.saved.length ?? 0, Icon: Bookmark },
          { label: "Closing Soon", val: dash?.closing_soon.length ?? 0, Icon: Clock },
          { label: "Applied", val: dash?.applied.length ?? 0, Icon: CheckCircle2 },
          { label: "Unread Alerts", val: notifs.filter((n) => !n.is_read).length, Icon: Bell },
        ].map(({ label, val, Icon }) => (
          <div key={label} className="rounded-sm border border-border bg-surface-1 p-4 flex items-center justify-between">
            <div>
              <p className="text-xs text-fg-subtle">{label}</p>
              <p className="font-display font-bold text-2xl text-fg tabular-nums mt-0.5">{val}</p>
            </div>
            <Icon className="h-5 w-5 text-accent" aria-hidden="true" />
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-border pb-3">
        {[
          { id: "saved" as const, label: "Saved & Applied", Icon: Bookmark },
          { id: "recommended" as const, label: "Recommended For You", Icon: Sparkles },
          { id: "notifications" as const, label: `Notifications (${notifs.length})`, Icon: Bell },
          { id: "profile" as const, label: "Profile & Preferences", Icon: Settings },
        ].map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`h-10 px-4 rounded-xs text-xs font-semibold inline-flex items-center gap-2 ${
              tab === id ? "bg-surface-2 text-fg border border-accent" : "text-fg-muted hover:bg-surface-1"
            }`}
          >
            <Icon className="h-3.5 w-3.5" aria-hidden="true" />
            {label}
          </button>
        ))}
      </div>

      {tab === "saved" && (
        <div className="space-y-6">
          {dash?.saved.length ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {dash.saved.map((c) => <CompetitionCard key={c.id} competition={c} />)}
            </div>
          ) : (
            <div className="rounded-md border border-border bg-surface-1 p-8 text-center space-y-3">
              <p className="text-sm font-medium text-fg">No saved competitions yet</p>
              <p className="text-xs text-fg-muted">Bookmark competitions to track deadlines and receive 7-day & 1-day email reminders.</p>
              <Link href="/discover" className="inline-flex h-10 px-4 rounded-xs cta-gradient text-xs font-semibold items-center">
                Explore Open Competitions
              </Link>
            </div>
          )}

          {dash && dash.applied.length > 0 && (
            <div className="space-y-3 pt-4 border-t border-border">
              <h2 className="font-display font-semibold text-base text-fg">Marked as Applied</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {dash.applied.map((c) => <CompetitionCard key={c.id} competition={c} />)}
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "recommended" && (
        <div className="space-y-4">
          <p className="text-xs text-fg-muted">
            Every recommendation filters strictly for open competitions matching your eligibility and explains why it was chosen.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {(dash?.recommended || []).map((c) => <CompetitionCard key={c.id} competition={c} />)}
          </div>
        </div>
      )}

      {tab === "notifications" && (
        <div className="space-y-2.5">
          {notifs.length === 0 ? (
            <p className="text-sm text-fg-muted rounded-md border border-border bg-surface-1 p-6">
              No notifications yet. Save open competitions to receive Colombo deadline reminders and extension alerts.
            </p>
          ) : (
            notifs.map((n) => (
              <div key={n.id} className="rounded-sm border border-border bg-surface-1 p-4 flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <p className="text-sm font-semibold text-fg">{n.title}</p>
                  <p className="text-xs text-fg-muted">{n.body}</p>
                  {n.action_url && (
                    <Link href={n.action_url} className="text-xs text-accent hover:underline inline-block pt-1">
                      View competition →
                    </Link>
                  )}
                </div>
                {!n.is_read && (
                  <button
                    type="button"
                    onClick={async () => {
                      await apiFetch(`/notifications/${n.id}/read`, { method: "POST" });
                      setNotifs((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
                    }}
                    className="text-xs text-accent hover:underline flex-shrink-0"
                  >
                    Mark read
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {tab === "profile" && (
        <form onSubmit={saveProfile} className="rounded-md border border-border bg-surface-1 p-6 space-y-6 max-w-2xl">
          <div className="space-y-1">
            <h2 className="font-display font-semibold text-lg text-fg">Personalisation & Alert Preferences</h2>
            <p className="text-xs text-fg-muted">
              Used strictly to match your Sri Lankan eligibility and filter relevant competition alerts (PDPA compliant).
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="prof-edu" className="block text-xs font-medium text-fg mb-1">Education Level</label>
              <select id="prof-edu" value={edu} onChange={(e) => setEdu(e.target.value)} className="w-full h-11 px-3 rounded-xs border border-border bg-bg text-sm text-fg">
                <option value="school">School Student</option>
                <option value="ol">G.C.E. O/L</option>
                <option value="al">G.C.E. A/L</option>
                <option value="undergraduate">Undergraduate</option>
                <option value="postgraduate">Postgraduate</option>
                <option value="graduate">Graduate</option>
                <option value="professional">Professional</option>
              </select>
            </div>
            <div>
              <label htmlFor="prof-dist" className="block text-xs font-medium text-fg mb-1">District</label>
              <select id="prof-dist" value={districtCode} onChange={(e) => setDistrictCode(e.target.value)} className="w-full h-11 px-3 rounded-xs border border-border bg-bg text-sm text-fg">
                <option value="">Select district</option>
                {districts.map((d) => <option key={d.code} value={d.code}>{d.name_en}</option>)}
              </select>
            </div>
          </div>

          {edu === "al" && (
            <div>
              <label htmlFor="prof-stream" className="block text-xs font-medium text-fg mb-1">A/L Stream</label>
              <select id="prof-stream" value={alStream} onChange={(e) => setAlStream(e.target.value)} className="w-full h-11 px-3 rounded-xs border border-border bg-bg text-sm text-fg">
                <option value="science">Science</option>
                <option value="technology">Technology</option>
                <option value="commerce">Commerce</option>
                <option value="arts">Arts</option>
              </select>
            </div>
          )}

          <div className="space-y-2">
            <span className="block text-xs font-medium text-fg">Preferred Categories</span>
            <div className="flex flex-wrap gap-2">
              {["technology", "academic", "business", "creative", "sports"].map((slug) => {
                const active = interests.includes(slug);
                return (
                  <button
                    key={slug}
                    type="button"
                    onClick={() =>
                      setInterests((prev) => (prev.includes(slug) ? prev.filter((x) => x !== slug) : [...prev, slug]))
                    }
                    className={`h-9 px-3 rounded-xs border text-xs capitalize font-medium ${
                      active ? "border-accent bg-surface-2 text-fg" : "border-border bg-bg text-fg-muted"
                    }`}
                  >
                    {slug}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="space-y-2 pt-3 border-t border-border text-xs text-fg">
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={emailEnabled} onChange={(e) => setEmailEnabled(e.target.checked)} />
              <span>Enable email notifications (honours 22:00–07:00 Asia/Colombo quiet hours)</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={remind7d} onChange={(e) => setRemind7d(e.target.checked)} />
              <span>Remind 7 days before saved competition deadlines</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={remind1d} onChange={(e) => setRemind1d(e.target.checked)} />
              <span>Remind 1 day before saved competition deadlines</span>
            </label>
          </div>

          {saveMsg && <p className="text-xs text-urgency-open">{saveMsg}</p>}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <button type="submit" className="h-11 px-5 rounded-sm cta-gradient text-sm font-semibold">
              Save Preferences
            </button>
            <button
              type="button"
              onClick={onEraseAccount}
              className="h-10 px-3 rounded-xs border border-urgency-critical/50 text-xs text-urgency-critical inline-flex items-center gap-1.5"
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" /> Erase My Account (PDPA)
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
