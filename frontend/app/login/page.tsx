"use client";

import { GraduationCap, LockKeyhole, ShieldCheck, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/components/auth-provider";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";

const DEMO = [
  { email: "advisor@eduflow.demo", password: "Advisor123!", role: "Advisor" },
  { email: "admin@eduflow.demo", password: "Admin123!", role: "Admin" },
  { email: "analyst@eduflow.demo", password: "Analyst123!", role: "Analyst" },
  { email: "viewer@eduflow.demo", password: "Viewer123!", role: "Viewer" },
];

export default function LoginPage() {
  const { login, user, ready } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("advisor@eduflow.demo");
  const [password, setPassword] = useState("Advisor123!");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (ready && user) router.replace("/");
  }, [ready, user, router]);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <section className="relative hidden flex-col justify-between bg-navy-900 p-12 text-white lg:flex">
        <div className="flex items-center gap-2.5">
          <span className="rounded-lg bg-white/10 p-2">
            <GraduationCap className="h-5 w-5" aria-hidden />
          </span>
          <div>
            <p className="text-sm font-semibold">EduFlow AI</p>
            <p className="text-[10px] uppercase tracking-[0.2em] text-white/50">
              Academic Operations Platform
            </p>
          </div>
        </div>
        <div className="max-w-md">
          <h1 className="text-3xl font-semibold leading-tight tracking-tight">
            Evidence-based student success, with humans in the loop.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-white/70">
            Specialized AI agents analyze academic performance, explain early-warning risk
            signals and prepare support interventions for human approval.
          </p>
          <ul className="mt-8 space-y-3 text-sm text-white/80">
            <li className="flex items-center gap-3">
              <ShieldCheck className="h-4 w-4 text-emerald-400" aria-hidden /> Human approval
              before any student communication
            </li>
            <li className="flex items-center gap-3">
              <Sparkles className="h-4 w-4 text-sky-400" aria-hidden /> ML-grounded risk
              explanations, never invented by an LLM
            </li>
            <li className="flex items-center gap-3">
              <LockKeyhole className="h-4 w-4 text-amber-400" aria-hidden /> Role-based access
              and full audit trail
            </li>
          </ul>
        </div>
        <p className="text-[11px] leading-relaxed text-white/40">
          Built on the Open University Learning Analytics Dataset (CC BY 4.0). The Open
          University does not endorse this project.
        </p>
      </section>

      <section className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2 lg:hidden">
            <span className="rounded-lg bg-navy-900 p-2 text-white">
              <GraduationCap className="h-5 w-5" aria-hidden />
            </span>
            <span className="text-sm font-semibold">EduFlow AI</span>
          </div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Sign in to EduFlow
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Use a demo account below or your institutional credentials.
          </p>

          <form onSubmit={onSubmit} className="mt-6 space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                autoComplete="username"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>
            {error ? (
              <p className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </p>
            ) : null}
            <Button type="submit" className="w-full" disabled={busy}>
              {busy ? "Signing in…" : "Sign in"}
            </Button>
          </form>

          <div className="mt-8">
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Demo accounts
            </p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO.map((account) => (
                <button
                  key={account.email}
                  type="button"
                  onClick={() => {
                    setEmail(account.email);
                    setPassword(account.password);
                  }}
                  className="rounded-md border border-slate-200 bg-white px-3 py-2 text-left text-xs transition-colors hover:border-navy-300 hover:bg-navy-50"
                >
                  <span className="font-medium text-slate-800">{account.role}</span>
                  <span className="block text-[10px] text-slate-400">{account.email}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
