"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, PlusCircle, ShieldCheck, CheckCircle2 } from "lucide-react";
import type { CompetitionCardOut, OrganisationSummaryOut } from "@competex/api-client";
import { apiFetch, ApiError } from "@/lib/api";
import { useApp } from "@/components/providers/AppProviders";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { CompetitionCard } from "@/components/competitions/CompetitionCard";

export default function OrganiserPortalPage() {
  const { user } = useApp();
  const [orgs, setOrgs] = useState<OrganisationSummaryOut[]>([]);
  const [comps, setComps] = useState<CompetitionCardOut[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  // Create Org Form
  const [orgName, setOrgName] = useState("");
  const [orgType, setOrgType] = useState("student_society");
  const [orgWebsite, setOrgWebsite] = useState("");
  const [orgDomain, setOrgDomain] = useState("");

  // Submit Competition Form
  const [selectedOrgId, setSelectedOrgId] = useState("");
  const [title, setTitle] = useState("");
  const [shortDesc, setShortDesc] = useState("");
  const [description, setDescription] = useState("");
  const [catSlug, setCatSlug] = useState("technology");
  const [eligibility, setEligibility] = useState("University undergraduates across Sri Lanka");
  const [deadline, setDeadline] = useState("");
  const [regUrl, setRegUrl] = useState("");
  const [format, setFormat] = useState("hybrid");

  async function loadAll() {
    const [o, c] = await Promise.all([
      apiFetch<OrganisationSummaryOut[]>("/organiser/organisations"),
      apiFetch<CompetitionCardOut[]>("/organiser/competitions"),
    ]);
    setOrgs(o);
    setComps(c);
    if (o.length > 0 && !selectedOrgId) setSelectedOrgId(o[0].id);
  }

  useEffect(() => {
    if (user) void loadAll();
  }, [user]);

  async function onCreateOrg(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const created = await apiFetch<OrganisationSummaryOut>("/organiser/organisations", {
        method: "POST",
        body: JSON.stringify({
          name: orgName,
          org_type: orgType,
          website_url: orgWebsite || undefined,
          official_email_domain: orgDomain || undefined,
        }),
      });
      setOrgName("");
      setOrgWebsite("");
      setOrgDomain("");
      setSelectedOrgId(created.id);
      setMsg(`Organisation '${created.name}' created with status 'unverified'. Request admin verification to earn the Officially Verified badge.`);
      await loadAll();
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : "Could not create organisation.");
    }
  }

  async function onRequestVerification(orgId: string) {
    setErr(null);
    try {
      await apiFetch("/organiser/verification-request", {
        method: "POST",
        body: JSON.stringify({
          organisation_id: orgId,
          evidence_type: "official_domain_email",
          evidence_url: orgs.find((o) => o.id === orgId)?.website_url || undefined,
          evidence_notes: "Verification requested via Organiser Portal.",
        }),
      });
      setMsg("Verification request submitted for administrator review.");
      await loadAll();
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : "Failed to submit verification request.");
    }
  }

  async function onSubmitCompetition(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const created = await apiFetch<CompetitionCardOut>("/organiser/competitions", {
        method: "POST",
        body: JSON.stringify({
          title,
          short_description: shortDesc,
          description,
          organiser_id: selectedOrgId,
          primary_category_slug: catSlug,
          eligibility_summary: eligibility,
          education_levels: ["undergraduate"],
          format,
          registration_deadline: deadline ? `${deadline}T18:29:59+00:00` : null,
          registration_deadline_precision: deadline ? "day" : "unknown",
          registration_url: regUrl,
          official_source_url: regUrl,
        }),
      });
      setTitle("");
      setShortDesc("");
      setDescription("");
      setRegUrl("");
      setMsg(
        created.verification_status === "officially_verified"
          ? `Published '${created.title}' as Officially Verified.`
          : `Submitted '${created.title}' for admin review (organisations must be admin-verified before auto-publishing).`,
      );
      await loadAll();
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : "Failed to submit competition.");
    }
  }

  if (!user) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center space-y-4">
        <h1 className="font-display font-bold text-2xl text-fg">COMPETEX Organiser Portal</h1>
        <p className="text-sm text-fg-muted">
          Universities, student societies, ministries, and companies can manage official competition listings and request institutional verification.
        </p>
        <Link href="/auth" className="inline-flex h-11 px-6 rounded-sm cta-gradient text-sm font-semibold items-center">
          Sign In or Register as Organiser
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      <header className="space-y-2">
        <p className="text-xs font-semibold uppercase tracking-wider text-accent">Organiser Portal</p>
        <h1 className="font-display font-bold text-display-lg text-fg">Manage Your Organisation & Competitions</h1>
        <p className="text-sm text-fg-muted">
          New organisations start as unverified. Submit official domain proof so administrators can verify your institution.
        </p>
      </header>

      {msg && (
        <div className="rounded-sm border border-urgency-open bg-surface-1 p-4 text-xs text-urgency-open flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 flex-shrink-0" aria-hidden="true" />
          <span>{msg}</span>
        </div>
      )}
      {err && <p className="text-xs text-urgency-critical">{err}</p>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left: Organisation Profile & Verification */}
        <section className="lg:col-span-5 space-y-6">
          <div className="rounded-md border border-border bg-surface-1 p-5 space-y-4">
            <h2 className="font-display font-semibold text-base text-fg flex items-center gap-2">
              <Building2 className="h-4 w-4 text-accent" aria-hidden="true" /> Your Organisations
            </h2>
            {orgs.length === 0 ? (
              <p className="text-xs text-fg-muted">Create your first organisation profile below to submit competitions.</p>
            ) : (
              <div className="space-y-3">
                {orgs.map((o) => (
                  <div key={o.id} className="rounded-xs border border-border bg-bg p-3.5 space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-fg">{o.name}</p>
                      <VerificationBadge
                        status={o.verification_status === "verified" ? "officially_verified" : "community_submitted"}
                      />
                    </div>
                    <p className="text-xs text-fg-subtle capitalize">Status: {o.verification_status}</p>
                    {o.verification_status === "unverified" && (
                      <button
                        type="button"
                        onClick={() => onRequestVerification(o.id)}
                        className="h-9 px-3 rounded-xs border border-accent text-xs font-medium text-accent hover:bg-surface-2 inline-flex items-center gap-1.5"
                      >
                        <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> Request Admin Verification
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <form onSubmit={onCreateOrg} className="rounded-md border border-border bg-surface-1 p-5 space-y-3.5">
            <h3 className="font-display font-semibold text-sm text-fg">Create Organisation Profile</h3>
            <input required value={orgName} onChange={(e) => setOrgName(e.target.value)} placeholder="e.g. IEEE Student Branch, University of Moratuwa" className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg" />
            <select value={orgType} onChange={(e) => setOrgType(e.target.value)} className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg">
              <option value="student_society">University Student Society</option>
              <option value="state_university">State University / Faculty</option>
              <option value="non_state_university">Non-State HEI</option>
              <option value="tech_body">Tech / Professional Body</option>
              <option value="government">Government Institution</option>
              <option value="corporate">Corporate / Sponsor</option>
            </select>
            <input type="url" value={orgWebsite} onChange={(e) => setOrgWebsite(e.target.value)} placeholder="Official website (https://...)" className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg" />
            <input value={orgDomain} onChange={(e) => setOrgDomain(e.target.value)} placeholder="Official email domain (e.g. uom.lk)" className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg" />
            <button type="submit" className="w-full h-10 rounded-xs cta-gradient text-xs font-semibold">
              Create Organisation
            </button>
          </form>
        </section>

        {/* Right: Submit Competition */}
        <section className="lg:col-span-7">
          <form onSubmit={onSubmitCompetition} className="rounded-md border border-border bg-surface-1 p-6 space-y-4">
            <h2 className="font-display font-semibold text-base text-fg flex items-center gap-2">
              <PlusCircle className="h-4 w-4 text-accent" aria-hidden="true" /> Submit a Competition
            </h2>
            {orgs.length === 0 ? (
              <p className="text-xs text-fg-muted">Create an organisation profile on the left first.</p>
            ) : (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] text-fg-subtle mb-1">Organiser</label>
                    <select value={selectedOrgId} onChange={(e) => setSelectedOrgId(e.target.value)} className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg">
                      {orgs.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-fg-subtle mb-1">Category</label>
                    <select value={catSlug} onChange={(e) => setCatSlug(e.target.value)} className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg">
                      <option value="technology">Technology</option>
                      <option value="academic">Academic & Olympiads</option>
                      <option value="business">Business & Entrepreneurship</option>
                      <option value="creative">Creative & Media</option>
                      <option value="sports">Sports & Esports</option>
                    </select>
                  </div>
                </div>
                <input required minLength={3} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Competition Title *" className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-sm text-fg" />
                <input required minLength={10} value={shortDesc} onChange={(e) => setShortDesc(e.target.value)} placeholder="One-line summary *" className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg" />
                <textarea required minLength={15} rows={4} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Full competition overview, stages, and prize details *" className="w-full p-3 rounded-xs border border-border bg-bg text-xs text-fg" />
                <input required value={eligibility} onChange={(e) => setEligibility(e.target.value)} placeholder="Eligibility (e.g. A/L students, Undergraduates) *" className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg" />
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-[11px] text-fg-subtle mb-1">Deadline (Colombo date)</label>
                    <input type="date" value={deadline} onChange={(e) => setDeadline(e.target.value)} className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg" />
                  </div>
                  <div>
                    <label className="block text-[11px] text-fg-subtle mb-1">Format</label>
                    <select value={format} onChange={(e) => setFormat(e.target.value)} className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg">
                      <option value="hybrid">Hybrid</option>
                      <option value="online">Online</option>
                      <option value="physical">Physical</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-fg-subtle mb-1">Official Registration URL *</label>
                    <input type="url" required value={regUrl} onChange={(e) => setRegUrl(e.target.value)} placeholder="https://..." className="w-full h-10 px-3 rounded-xs border border-border bg-bg text-xs text-fg" />
                  </div>
                </div>
                <button type="submit" className="h-11 px-6 rounded-sm cta-gradient text-sm font-semibold">
                  Submit Competition
                </button>
              </>
            )}
          </form>
        </section>
      </div>

      {comps.length > 0 && (
        <section className="space-y-4">
          <h2 className="font-display font-semibold text-lg text-fg">Your Submitted Competitions</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {comps.map((c) => <CompetitionCard key={c.id} competition={c} />)}
          </div>
        </section>
      )}
    </div>
  );
}
