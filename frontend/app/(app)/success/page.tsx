"use client";

import { ClipboardCheck, PlayCircle, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { useAuth } from "@/components/auth-provider";
import { PriorityBadge, RiskBadge, StatusBadge } from "@/components/risk-badge";
import { EmptyState, ErrorState, LoadingState, PageHeader } from "@/components/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/input";
import { useApi } from "@/hooks/use-api";
import { formatPercent } from "@/lib/utils";
import { api } from "@/services/api";
import type { CaseItem } from "@/services/types";

const PRIORITY_ORDER: Record<string, number> = { high: 0, medium: 1, low: 2 };

export default function SuccessPage() {
  const { user } = useAuth();
  const canReview = user?.role === "advisor" || user?.role === "admin";
  const cases = useApi<{ items: CaseItem[]; total: number }>(() => api.cases(), []);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  async function review(id: string, decision: "approved" | "rejected") {
    setBusy(id);
    setFeedback(null);
    try {
      await api.reviewCase(id, decision, notes[id] ?? "");
      setFeedback(`Case ${id.slice(0, 8)} ${decision}. No communication was sent automatically.`);
      await cases.reload();
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Review failed");
    } finally {
      setBusy(null);
    }
  }

  async function runEarlyWarning() {
    setBusy("run");
    setFeedback(null);
    try {
      const result = await api.runEarlyWarning({});
      const caseId = (result.case as { id?: string } | null)?.id;
      setFeedback(
        `Early-warning workflow completed (${String(result.status)}). ${
          caseId ? `Support case ${caseId.slice(0, 8)} created for review.` : ""
        }`,
      );
      await cases.reload();
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Workflow failed");
    } finally {
      setBusy(null);
    }
  }

  const items = [...(cases.data?.items ?? [])].sort(
    (a, b) => (PRIORITY_ORDER[a.priority] ?? 9) - (PRIORITY_ORDER[b.priority] ?? 9),
  );

  return (
    <div>
      <PageHeader
        title="Student Success"
        description="Prioritized support cases with evidence, recommended interventions and mandatory human approval. EduFlow AI never contacts students automatically."
        actions={
          canReview ? (
            <Button onClick={runEarlyWarning} disabled={busy !== null} size="sm">
              <PlayCircle className="h-4 w-4" aria-hidden />
              {busy === "run" ? "Running…" : "Run early-warning"}
            </Button>
          ) : null
        }
      />

      {feedback ? (
        <p className="mb-4 rounded-md border border-slate-200 bg-white px-3 py-2 text-xs text-slate-600">
          {feedback}
        </p>
      ) : null}

      {cases.loading ? <LoadingState /> : null}
      {cases.error ? <ErrorState message={cases.error} onRetry={cases.reload} /> : null}
      {cases.data && items.length === 0 ? (
        <EmptyState label="No support cases yet. Run the early-warning workflow to create one." />
      ) : null}

      <div className="space-y-4">
        {items.map((item) => (
          <Card key={item.id}>
            <CardHeader className="flex-row flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <CardTitle className="text-base">
                    Student{" "}
                    <Link
                      href={`/students/${item.student_id}`}
                      className="text-navy-700 hover:underline"
                    >
                      {item.student_id}
                    </Link>
                  </CardTitle>
                  <PriorityBadge priority={item.priority} />
                  <RiskBadge band={item.risk_band} />
                  <StatusBadge status={item.status} />
                  {item.evidence?.draft_approved ? (
                    <Badge tone="success">Draft approved</Badge>
                  ) : null}
                </div>
                <CardDescription className="mt-1">
                  {item.module} · {item.presentation} · ML risk{" "}
                  {formatPercent(item.risk_score)} · created{" "}
                  {new Date(item.created_at).toLocaleString()}
                </CardDescription>
              </div>
              <Badge tone="outline">
                <ShieldCheck className="mr-1 h-3 w-3" aria-hidden /> Human approval required
              </Badge>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-slate-700">{item.summary}</p>

              <div>
                <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                  Recommended interventions
                </p>
                <pre className="whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-xs leading-relaxed text-slate-600">
                  {item.recommendation || "No recommendation recorded."}
                </pre>
              </div>

              <details className="rounded-md border border-slate-200">
                <summary className="cursor-pointer px-3 py-2 text-xs font-medium text-slate-600">
                  Draft communication (requires approval)
                </summary>
                <pre className="whitespace-pre-wrap border-t border-slate-100 p-3 text-xs leading-relaxed text-slate-600">
                  {item.communication_draft || "No draft prepared."}
                </pre>
              </details>

              {canReview && ["pending_review", "open", "in_review"].includes(item.status) ? (
                <div className="space-y-2 rounded-md border border-slate-200 p-3">
                  <Textarea
                    placeholder="Review notes (recorded in the audit trail)…"
                    value={notes[item.id] ?? ""}
                    onChange={(event) =>
                      setNotes((current) => ({ ...current, [item.id]: event.target.value }))
                    }
                  />
                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="success"
                      disabled={busy !== null}
                      onClick={() => review(item.id, "approved")}
                    >
                      <ClipboardCheck className="h-3.5 w-3.5" aria-hidden /> Approve draft
                    </Button>
                    <Button
                      size="sm"
                      variant="danger"
                      disabled={busy !== null}
                      onClick={() => review(item.id, "rejected")}
                    >
                      Reject
                    </Button>
                  </div>
                </div>
              ) : item.decision ? (
                <p className="rounded-md bg-slate-50 p-3 text-xs text-slate-600">
                  Decision: <strong>{item.decision}</strong>
                  {item.decision_notes ? ` · ${item.decision_notes}` : ""}
                </p>
              ) : (
                <p className="text-xs text-slate-400">
                  Your role can view cases but not approve communications.
                </p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
