"use client";

import { ArrowLeft, Brain, ShieldAlert } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { DataTable } from "@/components/data-table";
import { RiskBadge, StatusBadge } from "@/components/risk-badge";
import { ErrorState, LoadingState, PageHeader } from "@/components/states";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useApi } from "@/hooks/use-api";
import { formatNumber, formatPercent, formatScore, titleCase } from "@/lib/utils";
import { api } from "@/services/api";
import type { RiskResponse, Row, StudentDetail } from "@/services/types";

export default function StudentDetailPage() {
  const params = useParams<{ id: string }>();
  const id = Number(params.id);
  const valid = Number.isFinite(id) && id > 0;
  const detail = useApi<StudentDetail>(valid ? () => api.student(id) : null, [id]);
  const risk = useApi<RiskResponse>(valid ? () => api.studentRisk(id) : null, [id]);
  const performance = useApi<Row>(valid ? () => api.studentPerformance(id) : null, [id]);

  if (!valid) return <ErrorState message="Invalid student id." />;

  return (
    <div>
      <Link
        href="/students"
        className="mb-4 inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> Back to students
      </Link>
      <PageHeader
        title={`Student ${id}`}
        description="Pseudonymous OULAD identifier. Risk indicators are decision support, not judgments about this student."
      />

      {detail.loading ? <LoadingState /> : null}
      {detail.error ? <ErrorState message={detail.error} onRetry={detail.reload} /> : null}

      {detail.data ? (
        <div className="space-y-6">
          <div className="grid gap-4 md:grid-cols-2">
            {detail.data.enrollments.map((enrollment) => (
              <Card key={String(enrollment.enrollment_id)}>
                <CardHeader className="flex-row items-start justify-between gap-3">
                  <div>
                    <CardTitle className="text-base">
                      {enrollment.code_module} · {enrollment.code_presentation}
                    </CardTitle>
                    <CardDescription>{enrollment.enrollment_id}</CardDescription>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <RiskBadge band={enrollment.rule_risk_band} />
                    <StatusBadge status={String(enrollment.success_band)} />
                  </div>
                </CardHeader>
                <CardContent>
                  <dl className="grid grid-cols-2 gap-3 text-sm">
                    <Metric label="Weighted score" value={formatScore(enrollment.weighted_score)} />
                    <Metric
                      label="Early assessments"
                      value={formatNumber(enrollment.early_assessments_submitted)}
                    />
                    <Metric label="60-day clicks" value={formatNumber(enrollment.clicks_first_60)} />
                    <Metric
                      label="Active days"
                      value={formatNumber(enrollment.active_days_first_60)}
                    />
                    <Metric label="Credits" value={formatNumber(enrollment.studied_credits)} />
                    <Metric label="Risk score" value={formatScore(enrollment.rule_risk_score)} />
                  </dl>
                  <div className="mt-4 rounded-md bg-slate-50 p-3 text-[11px] leading-relaxed text-slate-500">
                    <span className="font-medium text-slate-600">Historical OULAD outcome:</span>{" "}
                    {enrollment.historical_final_result} · {enrollment.historical_outcome_note}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          <Card>
            <CardHeader className="flex-row items-center gap-2">
              <Brain className="h-4 w-4 text-navy-700" aria-hidden />
              <div>
                <CardTitle>ML withdrawal-risk predictions (day-60 cutoff)</CardTitle>
                <CardDescription>
                  Probabilities come from the trained model, never from an LLM. SHAP factors
                  explain the main contributors.
                </CardDescription>
              </div>
            </CardHeader>
            <CardContent>
              {risk.loading ? <LoadingState label="Scoring student…" /> : null}
              {risk.error ? <ErrorState message={risk.error} onRetry={risk.reload} /> : null}
              {risk.data && !risk.data.ml_available ? (
                <p className="rounded-md bg-amber-50 p-3 text-xs text-amber-800">
                  The ML model is not available in this deployment. Rule-based indicators below
                  are still shown. No probability is fabricated.
                </p>
              ) : null}
              {risk.data?.ml_predictions?.length ? (
                <div className="space-y-3">
                  {risk.data.ml_predictions.map((prediction) => (
                    <div
                      key={prediction.enrollment_id}
                      className="rounded-lg border border-slate-200 p-4"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <p className="text-sm font-medium">
                            {prediction.module} · {prediction.presentation}
                          </p>
                          <p className="text-[11px] text-slate-400">
                            {prediction.model_type} v{prediction.model_version} · cutoff day{" "}
                            {prediction.cutoff_day}
                          </p>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-lg font-semibold text-slate-900">
                            {formatPercent(prediction.probability_withdrawn)}
                          </span>
                          <RiskBadge band={prediction.risk_band} />
                        </div>
                      </div>
                      {prediction.top_factors?.length ? (
                        <ul className="mt-3 grid gap-1.5 sm:grid-cols-2">
                          {prediction.top_factors.map((factor) => (
                            <li
                              key={factor.feature}
                              className="flex items-center justify-between rounded-md bg-slate-50 px-2.5 py-1.5 text-[11px]"
                            >
                              <span className="text-slate-600">{titleCase(factor.feature)}</span>
                              <Badge
                                tone={factor.direction === "increases_risk" ? "danger" : "success"}
                              >
                                {factor.direction === "increases_risk" ? "▲ risk" : "▼ risk"}
                              </Badge>
                            </li>
                          ))}
                        </ul>
                      ) : null}
                      <p className="mt-3 text-[10px] text-slate-400">{prediction.caveat}</p>
                    </div>
                  ))}
                </div>
              ) : risk.data?.ml_available ? (
                <p className="text-sm text-slate-500">No scored enrollment for this student.</p>
              ) : null}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex-row items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-amber-600" aria-hidden />
              <div>
                <CardTitle>Rule-based indicators</CardTitle>
                <CardDescription>
                  Transparent thresholds over early engagement and assessment data.
                </CardDescription>
              </div>
            </CardHeader>
            <CardContent>
              <DataTable
                rows={detail.data.dropout_indicators}
                columns={[
                  "code_module",
                  "code_presentation",
                  "rule_risk_band",
                  "rule_risk_score",
                  "early_engagement_percentile",
                  "historical_withdrawn",
                  "unregistered_historically",
                ]}
              />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Assessment performance</CardTitle>
              <CardDescription>Per-enrollment aggregates with course-level context.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <DataTable rows={detail.data.performance} maxRows={6} />
              {performance.data ? (
                <DataTable
                  rows={(performance.data.assessment_level as Row[]) ?? []}
                  columns={[
                    "code_module",
                    "assessment_type",
                    "date",
                    "weight",
                    "submissions",
                    "mean_score",
                    "pass_rate",
                  ]}
                  maxRows={8}
                />
              ) : null}
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
        {label}
      </dt>
      <dd className="mt-0.5 text-sm font-medium text-slate-800">{value}</dd>
    </div>
  );
}
