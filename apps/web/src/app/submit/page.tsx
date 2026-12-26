"use client";

import React, { useState } from "react";
import { Link2, Image as ImageIcon, CheckCircle2, Upload, ShieldCheck } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";

interface ExtractedPreview {
  title: string | null;
  organiser: string | null;
  category_slug: string | null;
  registration_deadline: string | null;
  confidence: number;
}

export default function SubmitCompetitionPage() {
  const [tab, setTab] = useState<"poster" | "link">("poster");
  const [sourceUrl, setSourceUrl] = useState("");
  const [posterFile, setPosterFile] = useState<File | null>(null);
  const [posterText, setPosterText] = useState("");
  const [submitterName, setSubmitterName] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{ submission_id: string; review_task_id: string; extracted_preview: ExtractedPreview } | null>(null);

  async function onSubmitLink(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setResult(null);
    try {
      const res = await apiFetch<{ submission_id: string; review_task_id: string; extracted_preview: ExtractedPreview }>(
        "/submissions/link",
        {
          method: "POST",
          body: JSON.stringify({
            source_url: sourceUrl,
            submitter_name: submitterName || undefined,
            notes: notes || undefined,
            announcement_text_hint: posterText || undefined,
          }),
        },
      );
      setResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit link.");
    } finally {
      setSubmitting(false);
    }
  }

  async function onSubmitPoster(e: React.FormEvent) {
    e.preventDefault();
    if (!posterFile) {
      setError("Please select a PNG, JPEG, or WebP poster image.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setResult(null);
    try {
      const fd = new FormData();
      fd.append("poster", posterFile);
      fd.append("poster_text", posterText);
      fd.append("source_url", sourceUrl);
      fd.append("submitter_name", submitterName);
      fd.append("notes", notes);
      const res = await apiFetch<{ submission_id: string; review_task_id: string; extracted_preview: ExtractedPreview }>(
        "/submissions/poster",
        { method: "POST", body: fd },
      );
      setResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to upload poster.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <header className="space-y-2">
        <p className="text-xs font-semibold uppercase tracking-wider text-accent">Community Contribution</p>
        <h1 className="font-display font-bold text-display-lg text-fg">Submit a Competition Poster or Link</h1>
        <p className="text-sm text-fg-muted">
          Most Sri Lankan competitions start as posters on WhatsApp, Instagram, or Facebook. Upload a poster or paste an
          official link — COMPETEX extracts structured fields with evidence and routes it for moderator review before publishing.
        </p>
      </header>

      {/* Mode Switcher */}
      <div className="grid grid-cols-2 gap-2 p-1 rounded-sm bg-surface-1 border border-border">
        <button
          type="button"
          onClick={() => { setTab("poster"); setError(null); }}
          className={`h-11 rounded-xs text-sm font-semibold inline-flex items-center justify-center gap-2 ${
            tab === "poster" ? "bg-surface-2 text-fg border border-accent" : "text-fg-muted"
          }`}
        >
          <ImageIcon className="h-4 w-4" aria-hidden="true" />
          Upload Poster Image
        </button>
        <button
          type="button"
          onClick={() => { setTab("link"); setError(null); }}
          className={`h-11 rounded-xs text-sm font-semibold inline-flex items-center justify-center gap-2 ${
            tab === "link" ? "bg-surface-2 text-fg border border-accent" : "text-fg-muted"
          }`}
        >
          <Link2 className="h-4 w-4" aria-hidden="true" />
          Submit Official Link
        </button>
      </div>

      <form
        onSubmit={tab === "poster" ? onSubmitPoster : onSubmitLink}
        className="rounded-md border border-border bg-surface-1 p-6 space-y-5"
      >
        {tab === "poster" && (
          <div className="space-y-1.5">
            <label htmlFor="poster-file" className="block text-xs font-semibold text-fg">
              Competition Poster Image (PNG / JPEG / WebP, max 5 MB)
            </label>
            <label
              htmlFor="poster-file"
              className="flex flex-col items-center justify-center gap-2 rounded-sm border border-dashed border-border-strong bg-bg p-6 cursor-pointer hover:border-accent"
            >
              <Upload className="h-6 w-6 text-accent" aria-hidden="true" />
              <span className="text-xs text-fg-muted">
                {posterFile ? posterFile.name : "Click to upload competition poster image"}
              </span>
              <input
                id="poster-file"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => setPosterFile(e.target.files?.[0] || null)}
                className="sr-only"
              />
            </label>
          </div>
        )}

        <div>
          <label htmlFor="sub-url" className="block text-xs font-semibold text-fg mb-1">
            Official Announcement or Registration URL {tab === "link" ? "*" : "(optional)"}
          </label>
          <input
            id="sub-url"
            type="url"
            required={tab === "link"}
            value={sourceUrl}
            onChange={(e) => setSourceUrl(e.target.value)}
            placeholder="https://uom.lk/competitions/..."
            className="w-full h-11 px-3 rounded-xs border border-border bg-bg text-sm text-fg"
          />
        </div>

        <div>
          <label htmlFor="sub-text" className="block text-xs font-semibold text-fg mb-1">
            Poster / Announcement Text (helps instant AI extraction & evidence matching)
          </label>
          <textarea
            id="sub-text"
            rows={5}
            value={posterText}
            onChange={(e) => setPosterText(e.target.value)}
            placeholder="Paste caption or poster text (title, organiser, deadline, eligibility, prize pool)..."
            className="w-full p-3 rounded-xs border border-border bg-bg text-sm text-fg"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="sub-name" className="block text-xs font-semibold text-fg mb-1">Your Name (for credit, optional)</label>
            <input
              id="sub-name"
              type="text"
              value={submitterName}
              onChange={(e) => setSubmitterName(e.target.value)}
              placeholder="Optional"
              className="w-full h-11 px-3 rounded-xs border border-border bg-bg text-sm text-fg"
            />
          </div>
          <div>
            <label htmlFor="sub-notes" className="block text-xs font-semibold text-fg mb-1">Notes for Reviewer</label>
            <input
              id="sub-notes"
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Shared on IEEE UoM Instagram"
              className="w-full h-11 px-3 rounded-xs border border-border bg-bg text-sm text-fg"
            />
          </div>
        </div>

        {error && <p className="text-xs text-urgency-critical">{error}</p>}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
          <p className="text-[11px] text-fg-subtle flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-urgency-open flex-shrink-0" aria-hidden="true" />
            All community submissions go through human review before going live.
          </p>
          <button
            type="submit"
            disabled={submitting}
            className="h-11 px-6 rounded-sm cta-gradient text-sm font-semibold flex-shrink-0"
          >
            {submitting ? "Extracting & Submitting…" : "Submit for Review"}
          </button>
        </div>
      </form>

      {result && (
        <div className="rounded-md border border-urgency-open bg-surface-1 p-6 space-y-3">
          <div className="flex items-center gap-2 text-urgency-open font-semibold text-sm">
            <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            <span>Submitted to Moderation Queue</span>
          </div>
          <p className="text-xs text-fg-muted">
            Review Task ID: <code className="font-mono text-fg">{result.review_task_id}</code>
          </p>
          <div className="grid grid-cols-2 gap-2 text-xs pt-2 border-t border-border">
            <div><span className="text-fg-subtle">Extracted Title:</span> <strong className="text-fg">{result.extracted_preview.title || "Needs review"}</strong></div>
            <div><span className="text-fg-subtle">Organiser:</span> <strong className="text-fg">{result.extracted_preview.organiser || "Needs review"}</strong></div>
            <div><span className="text-fg-subtle">Category:</span> <strong className="text-fg">{result.extracted_preview.category_slug || "Needs review"}</strong></div>
            <div><span className="text-fg-subtle">Confidence:</span> <strong className="text-fg tabular-nums">{Math.round(result.extracted_preview.confidence * 100)}%</strong></div>
          </div>
        </div>
      )}
    </div>
  );
}
