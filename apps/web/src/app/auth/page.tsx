"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Lock, Mail, User, ShieldCheck } from "lucide-react";
import { api, apiFetch, ApiError } from "@/lib/api";
import { useApp } from "@/components/providers/AppProviders";

export default function AuthPage() {
  const router = useRouter();
  const { setUser } = useApp();
  const [mode, setMode] = useState<"login" | "register" | "reset">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<"user" | "organiser">("user");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      if (mode === "login") {
        const u = await api.login(email, password);
        setUser(u);
        router.push("/dashboard");
      } else if (mode === "register") {
        const u = await api.register(email, password, fullName, role);
        setUser(u);
        router.push(role === "organiser" ? "/organiser" : "/dashboard");
      } else {
        await apiFetch("/auth/password-reset/request", {
          method: "POST",
          body: JSON.stringify({ email }),
        });
        setNotice("If an account exists for that email, password reset instructions have been sent.");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Authentication failed. Please check your details.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-12 lg:py-20">
      <div className="rounded-lg border border-border-strong bg-surface-1 p-6 sm:p-8 space-y-6">
        <div className="space-y-1">
          <h1 className="font-display font-bold text-2xl text-fg">
            {mode === "login" ? "Sign in to COMPETEX" : mode === "register" ? "Create your account" : "Reset password"}
          </h1>
          <p className="text-xs text-fg-muted">
            Save Sri Lankan competitions, get 7-day & 1-day Colombo deadline reminders, or publish as an organiser.
          </p>
        </div>

        {/* Mode Switcher */}
        <div className="grid grid-cols-2 gap-1 p-1 rounded-sm bg-surface-2 border border-border">
          <button
            type="button"
            onClick={() => { setMode("login"); setError(null); }}
            className={`h-9 rounded-xs text-xs font-semibold ${mode === "login" ? "bg-surface-1 text-fg" : "text-fg-muted"}`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => { setMode("register"); setError(null); }}
            className={`h-9 rounded-xs text-xs font-semibold ${mode === "register" ? "bg-surface-1 text-fg" : "text-fg-muted"}`}
          >
            Register
          </button>
        </div>

        <form onSubmit={onSubmit} className="space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label htmlFor="auth-name" className="block text-xs font-medium text-fg-muted mb-1">Full Name</label>
                <div className="relative">
                  <User className="h-4 w-4 text-fg-subtle absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
                  <input
                    id="auth-name"
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Kavindu Perera"
                    className="w-full h-11 pl-9 pr-3 rounded-xs border border-border bg-bg text-sm text-fg"
                  />
                </div>
              </div>
              <div>
                <span className="block text-xs font-medium text-fg-muted mb-1">Account Type</span>
                <div className="grid grid-cols-2 gap-2">
                  {[
                    { id: "user" as const, label: "Student / Competitor" },
                    { id: "organiser" as const, label: "Competition Organiser" },
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setRole(opt.id)}
                      className={`h-10 rounded-xs border text-xs font-medium ${
                        role === opt.id ? "border-accent bg-surface-2 text-fg" : "border-border bg-bg text-fg-muted"
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          <div>
            <label htmlFor="auth-email" className="block text-xs font-medium text-fg-muted mb-1">Email Address</label>
            <div className="relative">
              <Mail className="h-4 w-4 text-fg-subtle absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
              <input
                id="auth-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@university.lk"
                className="w-full h-11 pl-9 pr-3 rounded-xs border border-border bg-bg text-sm text-fg"
              />
            </div>
          </div>

          {mode !== "reset" && (
            <div>
              <label htmlFor="auth-password" className="block text-xs font-medium text-fg-muted mb-1">Password</label>
              <div className="relative">
                <Lock className="h-4 w-4 text-fg-subtle absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
                <input
                  id="auth-password"
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                  className="w-full h-11 pl-9 pr-3 rounded-xs border border-border bg-bg text-sm text-fg"
                />
              </div>
            </div>
          )}

          {error && <p className="text-xs text-urgency-critical">{error}</p>}
          {notice && <p className="text-xs text-urgency-open">{notice}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full h-11 rounded-sm cta-gradient text-sm font-semibold"
          >
            {loading
              ? "Please wait…"
              : mode === "login"
                ? "Sign In"
                : mode === "register"
                  ? "Create Account"
                  : "Send Reset Link"}
          </button>
        </form>

        <div className="flex items-center justify-between text-xs text-fg-subtle pt-2 border-t border-border">
          <button
            type="button"
            onClick={() => setMode(mode === "reset" ? "login" : "reset")}
            className="text-accent hover:underline"
          >
            {mode === "reset" ? "Back to sign in" : "Forgot password?"}
          </button>
          <span className="inline-flex items-center gap-1">
            <ShieldCheck className="h-3.5 w-3.5 text-urgency-open" aria-hidden="true" /> Argon2 + httpOnly
          </span>
        </div>
      </div>
    </div>
  );
}
