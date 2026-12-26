"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Mail, CheckCircle2, Shield } from "lucide-react";
import { api } from "@/lib/api";

export function Footer() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [message, setMessage] = useState("");

  async function onSubscribe(e: React.FormEvent) {
    e.preventDefault();
    if (!email.trim()) return;
    setStatus("loading");
    try {
      await api.subscribeNewsletter(email.trim());
      setStatus("done");
      setMessage("Subscribed to weekly Sri Lankan competition digests. One-click unsubscribe included in every email.");
      setEmail("");
    } catch {
      setStatus("error");
      setMessage("Please enter a valid email address and try again.");
    }
  }

  return (
    <footer className="border-t border-border bg-surface-1 mt-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-12 lg:py-16">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10">
          {/* Brand + Trust Note */}
          <div className="lg:col-span-4 space-y-4">
            <div className="flex items-center gap-2.5">
              <span className="h-8 w-8 rounded-sm cta-gradient flex items-center justify-center font-display font-bold text-sm">
                CX
              </span>
              <div>
                <p className="font-display font-bold text-base text-fg">COMPETEX Sri Lanka</p>
                <p className="text-xs text-fg-subtle">Discover. Compete. Achieve.</p>
              </div>
            </div>
            <p className="text-sm text-fg-muted leading-relaxed">
              Sri Lanka&apos;s centralised competition intelligence platform. Every listing carries a traceable official
              source, field-level evidence, and Asia/Colombo (UTC+05:30) deadline tracking.
            </p>
            <div className="inline-flex items-center gap-2 text-xs text-fg-subtle">
              <Shield className="h-4 w-4 text-urgency-open flex-shrink-0" aria-hidden="true" />
              <span>PDPA No. 9 of 2022 compliant · Official registration links only</span>
            </div>
          </div>

          {/* Navigation columns */}
          <div className="lg:col-span-4 grid grid-cols-2 gap-6 text-sm">
            <div className="space-y-2.5">
              <h2 className="font-display font-semibold text-xs uppercase tracking-wider text-fg-subtle">Explore</h2>
              <ul className="space-y-2 text-fg-muted">
                <li><Link href="/discover" className="hover:text-fg">Discover All</Link></li>
                <li><Link href="/discover?status=closing_soon" className="hover:text-fg">Closing Soon</Link></li>
                <li><Link href="/categories" className="hover:text-fg">Categories</Link></li>
                <li><Link href="/organisations" className="hover:text-fg">Organisations</Link></li>
                <li><Link href="/design-system" className="hover:text-fg">Design System</Link></li>
              </ul>
            </div>
            <div className="space-y-2.5">
              <h2 className="font-display font-semibold text-xs uppercase tracking-wider text-fg-subtle">Contribute</h2>
              <ul className="space-y-2 text-fg-muted">
                <li><Link href="/submit" className="hover:text-fg">Submit Poster or Link</Link></li>
                <li><Link href="/organiser" className="hover:text-fg">Organiser Portal</Link></li>
                <li><Link href="/dashboard" className="hover:text-fg">My Opportunities</Link></li>
                <li><Link href="/about" className="hover:text-fg">Trust & Verification</Link></li>
                <li><Link href="/admin" className="hover:text-fg">Admin Console</Link></li>
              </ul>
            </div>
          </div>

          {/* Newsletter */}
          <div className="lg:col-span-4 space-y-3">
            <h2 className="font-display font-semibold text-sm text-fg">Weekly Competition Digest</h2>
            <p className="text-xs text-fg-muted">
              Get newly verified Sri Lankan hackathons, olympiads, and closing-soon alerts delivered once a week.
            </p>
            <form onSubmit={onSubscribe} className="flex flex-col sm:flex-row gap-2">
              <label htmlFor="footer-newsletter-email" className="sr-only">Email address</label>
              <div className="relative flex-1">
                <Mail className="h-4 w-4 text-fg-subtle absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
                <input
                  id="footer-newsletter-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@university.lk"
                  className="w-full h-11 pl-9 pr-3 rounded-sm border border-border bg-bg text-sm text-fg placeholder:text-fg-subtle"
                />
              </div>
              <button
                type="submit"
                disabled={status === "loading"}
                className="h-11 px-4 rounded-sm cta-gradient text-sm font-semibold flex-shrink-0"
              >
                {status === "loading" ? "Subscribing…" : "Subscribe"}
              </button>
            </form>
            {status === "done" && (
              <p className="text-xs text-urgency-open flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 flex-shrink-0" aria-hidden="true" />
                {message}
              </p>
            )}
            {status === "error" && <p className="text-xs text-urgency-critical">{message}</p>}
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-border flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-fg-subtle">
          <p>© {new Date().getFullYear()} COMPETEX Sri Lanka. Built for Sri Lankan students, innovators, and organisers.</p>
          <p>Timezone: Asia/Colombo (UTC+05:30)</p>
        </div>
      </div>
    </footer>
  );
}
