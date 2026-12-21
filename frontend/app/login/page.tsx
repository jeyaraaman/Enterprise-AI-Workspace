"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Bot,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  ArrowRight,
  Sparkles,
  ShieldCheck,
  Database,
  Search,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { login } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;

    setError("");
    setLoading(true);

    try {
      const data = await login(email.trim(), password);
      localStorage.setItem("access_token", data.access_token);
      router.push("/");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Login failed. Please check your credentials."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="relative flex min-h-screen w-full overflow-hidden bg-[#111113] text-zinc-100">

      {/* Background effects */}
      <div className="pointer-events-none absolute -left-40 -top-40 h-96 w-96 rounded-full bg-violet-600/[0.10] blur-[120px]" />
      <div className="pointer-events-none absolute -bottom-40 -right-40 h-96 w-96 rounded-full bg-fuchsia-600/[0.08] blur-[120px]" />

      {/* Left branding panel */}
      <section className="relative hidden min-h-screen w-1/2 flex-col justify-between overflow-hidden border-r border-white/[0.06] bg-[#151518] px-9 py-7 lg:flex xl:px-12 xl:py-8">

        <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-violet-500/[0.07] via-transparent to-fuchsia-500/[0.04]" />

        {/* Brand */}
        <div className="relative z-10 flex shrink-0 items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500 to-fuchsia-600 shadow-lg shadow-violet-950/40">
            <Bot className="h-6 w-6 text-white" />
          </div>

          <div>
            <h1 className="text-lg font-bold tracking-tight text-white">
              Enterprise AI
            </h1>
            <p className="text-xs text-zinc-500">
              Intelligent Workspace
            </p>
          </div>
        </div>

        {/* Main branding content */}
        <div className="relative z-10 w-full">

          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-violet-400/20 bg-violet-500/[0.08] px-4 py-2 text-xs font-semibold uppercase tracking-wider text-violet-300">
            <Sparkles className="h-4 w-4" />
            Enterprise intelligence
          </div>

          <h2 className="max-w-xl text-4xl font-bold leading-[1.12] tracking-tight text-white xl:text-5xl">
            Your knowledge.
            <br />
            <span className="bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
              One intelligent workspace.
            </span>
          </h2>

          <p className="mt-5 max-w-lg text-sm leading-7 text-zinc-400 xl:text-base">
            Bring your enterprise documents, AI-powered knowledge
            retrieval and web research together in one secure workspace.
          </p>

          {/* Feature cards */}
          <div className="mt-7 grid grid-cols-3 gap-3 xl:gap-4">

            <div className="min-w-0 rounded-xl border border-white/[0.07] bg-[#1b1b1e] p-3 transition hover:border-violet-400/30 hover:bg-[#202024] xl:p-4">
              <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-xl border border-violet-400/15 bg-violet-500/10">
                <Database className="h-5 w-5 text-violet-300" />
              </div>

              <h3 className="text-xs font-semibold text-zinc-200 xl:text-sm">
                Knowledge Base
              </h3>

              <p className="mt-2 text-[11px] leading-5 text-zinc-500 xl:text-xs">
                Organize and retrieve company documents.
              </p>
            </div>

            <div className="min-w-0 rounded-xl border border-white/[0.07] bg-[#1b1b1e] p-3 transition hover:border-violet-400/30 hover:bg-[#202024] xl:p-4">
              <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-xl border border-violet-400/15 bg-violet-500/10">
                <Sparkles className="h-5 w-5 text-violet-300" />
              </div>

              <h3 className="text-xs font-semibold text-zinc-200 xl:text-sm">
                AI Assistant
              </h3>

              <p className="mt-2 text-[11px] leading-5 text-zinc-500 xl:text-xs">
                Get answers grounded in your information.
              </p>
            </div>

            <div className="min-w-0 rounded-xl border border-white/[0.07] bg-[#1b1b1e] p-3 transition hover:border-violet-400/30 hover:bg-[#202024] xl:p-4">
              <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-xl border border-fuchsia-400/15 bg-fuchsia-500/10">
                <Search className="h-5 w-5 text-fuchsia-300" />
              </div>

              <h3 className="text-xs font-semibold text-zinc-200 xl:text-sm">
                Web Research
              </h3>

              <p className="mt-2 text-[11px] leading-5 text-zinc-500 xl:text-xs">
                Explore information beyond your documents.
              </p>
            </div>

          </div>
        </div>

        {/* Footer */}
        <footer className="relative z-10 flex shrink-0 items-center justify-between gap-4 border-t border-white/[0.06] pt-4 text-[11px] text-zinc-600">
          <span>Enterprise AI Workspace</span>
          <span>Intelligence, organized.</span>
        </footer>
      </section>

      {/* Right login panel */}
      <section className="relative flex min-h-screen min-w-0 flex-1 items-center justify-center overflow-hidden px-5 py-8 sm:px-8">

        <div className="pointer-events-none absolute right-[-100px] top-[-100px] h-80 w-80 rounded-full bg-violet-600/[0.07] blur-[110px]" />

        <div className="relative z-10 w-full max-w-md">

          {/* Mobile brand */}
          <div className="mb-7 flex items-center gap-3 lg:hidden">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-600 shadow-lg shadow-violet-950/40">
              <Bot className="h-6 w-6 text-white" />
            </div>

            <div>
              <h1 className="font-bold text-white">
                Enterprise AI
              </h1>
              <p className="text-xs text-zinc-500">
                Intelligent Workspace
              </p>
            </div>
          </div>

          {/* Login heading */}
          <div className="mb-7">
            <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-violet-400/20 bg-violet-500/10">
              <LockKeyhole className="h-5 w-5 text-violet-300" />
            </div>

            <h2 className="text-3xl font-bold tracking-tight text-white">
              Welcome back
            </h2>

            <p className="mt-2 text-sm leading-6 text-zinc-400">
              Sign in to access your intelligent enterprise workspace.
            </p>
          </div>

          {/* Login form */}
          <form onSubmit={handleSubmit} className="space-y-4">

            <div>
              <label
                htmlFor="email"
                className="mb-2 block text-sm font-medium text-zinc-300"
              >
                Email address
              </label>

              <div className="relative">
                <Mail className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-zinc-500" />

                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  autoComplete="email"
                  required
                  disabled={loading}
                  className="w-full rounded-xl border border-white/[0.1] bg-[#1b1b1e] py-3 pl-12 pr-4 text-sm text-white outline-none transition placeholder:text-zinc-600 hover:border-white/[0.16] focus:border-violet-400/60 focus:ring-2 focus:ring-violet-500/10 disabled:opacity-60"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="password"
                className="mb-2 block text-sm font-medium text-zinc-300"
              >
                Password
              </label>

              <div className="relative">
                <LockKeyhole className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-zinc-500" />

                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                  required
                  disabled={loading}
                  className="w-full rounded-xl border border-white/[0.1] bg-[#1b1b1e] py-3 pl-12 pr-12 text-sm text-white outline-none transition placeholder:text-zinc-600 hover:border-white/[0.16] focus:border-violet-400/60 focus:ring-2 focus:ring-violet-500/10 disabled:opacity-60"
                />

                <button
                  type="button"
                  onClick={() => setShowPassword((current) => !current)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-zinc-500 transition hover:text-violet-300"
                >
                  {showPassword ? (
                    <EyeOff className="h-5 w-5" />
                  ) : (
                    <Eye className="h-5 w-5" />
                  )}
                </button>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                className="flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/[0.07] p-3 text-sm text-red-300"
              >
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading || !email.trim() || !password}
              className="group flex w-full items-center justify-center gap-3 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-5 py-3.5 text-sm font-semibold text-white shadow-lg shadow-violet-950/30 transition hover:-translate-y-0.5 hover:brightness-110 hover:shadow-violet-900/30 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:translate-y-0"
            >
              {loading ? (
                <>
                  <Loader2 className="h-5 w-5 animate-spin" />
                  Signing in...
                </>
              ) : (
                <>
                  Sign in to workspace
                  <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
                </>
              )}
            </button>
          </form>

          {/* Security note */}
          <div className="mt-6 flex items-start gap-3 rounded-xl border border-white/[0.07] bg-[#1b1b1e]/70 p-3.5">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-emerald-400" />

            <div>
              <p className="text-xs font-semibold text-zinc-300">
                Your workspace is protected
              </p>

              <p className="mt-1 text-xs leading-5 text-zinc-500">
                Sign in with your registered account to access your
                private enterprise knowledge.
              </p>
            </div>
          </div>

          <p className="mt-6 text-center text-xs text-zinc-600">
            Enterprise AI Workspace · Secure access
          </p>
        </div>
      </section>
    </main>
  );
}
