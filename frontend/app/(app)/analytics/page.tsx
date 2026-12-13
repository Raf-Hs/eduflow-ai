"use client";

import { DistributionBars, SimpleBars, TrendLine } from "@/components/charts";
import { ErrorState, LoadingState, PageHeader } from "@/components/states";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useApi } from "@/hooks/use-api";
import { formatNumber, formatPercent, formatScore } from "@/lib/utils";
import { api } from "@/services/api";
import type { Row } from "@/services/types";

export default function AnalyticsPage() {
  const academic = useApi<Row>(() => api.analyticsPerformance(), []);
  const engagement = useApi<Row>(() => api.analyticsEngagement(), []);
  const dropout = useApi<Row>(() => api.analyticsDropout(), []);

  return (
    <div>
      <PageHeader
        title="Analytics"
        description="Academic performance, engagement and withdrawal analysis from the Gold analytical layer. Historical outcomes are retrospective statistics."
      />

      <div className="space-y-6">
        <section>
          <h2 className="mb-3 text-sm font-semibold text-slate-700">Academic performance</h2>
          {academic.loading ? <LoadingState /> : null}
          {academic.error ? <ErrorState message={academic.error} onRetry={academic.reload} /> : null}
          {academic.data ? (
            <div className="grid gap-4 lg:grid-cols-3">
              <Card>
                <CardHeader>
                  <CardTitle>Mean weighted score</CardTitle>
                  <CardDescription>All enrollments</CardDescription>
                </CardHeader>
                <CardContent>
                  <p className="text-3xl font-semibold">{formatScore(academic.data.mean_score)}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    Median {formatScore(academic.data.median_score)}
                  </p>
                </CardContent>
              </Card>
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Score distribution</CardTitle>
                  <CardDescription>Weighted assessment score bands</CardDescription>
                </CardHeader>
                <CardContent>
                  <DistributionBars data={academic.data.score_distribution as Record<string, number>} />
                </CardContent>
              </Card>
              <Card className="lg:col-span-3">
                <CardHeader>
                  <CardTitle>Module comparison</CardTitle>
                  <CardDescription>Mean weighted score and pass rate by module</CardDescription>
                </CardHeader>
                <CardContent>
                  <SimpleBars
                    data={(academic.data.by_module as Row[]) ?? []}
                    xKey="code_module"
                    series={[
                      { key: "mean_weighted_score", label: "Mean score", color: "#1e3a8a" },
                      { key: "pass_rate", label: "Pass rate", color: "#14b8a6" },
                    ]}
                  />
                </CardContent>
              </Card>
            </div>
          ) : null}
        </section>

        <section>
          <h2 className="mb-3 text-sm font-semibold text-slate-700">Engagement</h2>
          {engagement.loading ? <LoadingState /> : null}
          {engagement.error ? (
            <ErrorState message={engagement.error} onRetry={engagement.reload} />
          ) : null}
          {engagement.data ? (
            <div className="grid gap-4 lg:grid-cols-3">
              <Card>
                <CardHeader>
                  <CardTitle>60-day engagement</CardTitle>
                  <CardDescription>Mean across all enrollments</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <Row label="Clicks" value={formatNumber(engagement.data.average_clicks_60d)} />
                  <Row
                    label="Active days"
                    value={formatNumber(engagement.data.average_active_days_60d)}
                  />
                  <Row
                    label="No VLE activity"
                    value={formatNumber(engagement.data.inactive_students)}
                  />
                </CardContent>
              </Card>
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Engagement by historical outcome</CardTitle>
                  <CardDescription>
                    Mean clicks in the first 60 days, grouped by OULAD's recorded result
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <SimpleBars
                    data={(engagement.data.by_historical_outcome as Row[]) ?? []}
                    xKey="historical_final_result"
                    series={[
                      { key: "mean_clicks", label: "Mean clicks", color: "#0ea5e9" },
                      { key: "mean_active_days", label: "Active days", color: "#8b5cf6" },
                    ]}
                  />
                </CardContent>
              </Card>
            </div>
          ) : null}
        </section>

        <section>
          <h2 className="mb-3 text-sm font-semibold text-slate-700">Withdrawal analysis</h2>
          {dropout.loading ? <LoadingState /> : null}
          {dropout.error ? <ErrorState message={dropout.error} onRetry={dropout.reload} /> : null}
          {dropout.data ? (
            <div className="grid gap-4 lg:grid-cols-3">
              <Card>
                <CardHeader>
                  <CardTitle>Risk-band validation</CardTitle>
                  <CardDescription>Historical withdrawal rate by rule band</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <Row
                    label="High-risk band"
                    value={formatPercent(
                      (dropout.data.risk_band_validation as Row)?.high_risk_withdrawn_rate,
                    )}
                  />
                  <Row
                    label="Low-risk band"
                    value={formatPercent(
                      (dropout.data.risk_band_validation as Row)?.low_risk_withdrawn_rate,
                    )}
                  />
                  <p className="rounded-md bg-slate-50 p-3 text-[11px] leading-relaxed text-slate-500">
                    {String(dropout.data.note)}
                  </p>
                </CardContent>
              </Card>
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Withdrawal rate by early-engagement decile</CardTitle>
                  <CardDescription>Decile 1 = highest engagement in the first 60 days</CardDescription>
                </CardHeader>
                <CardContent>
                  <TrendLine
                    data={(dropout.data.early_engagement_deciles as Row[]) ?? []}
                    xKey="early_engagement_decile"
                    series={[
                      { key: "withdrawn_rate", label: "Withdrawn rate", color: "#ef4444" },
                    ]}
                  />
                </CardContent>
              </Card>
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between border-b border-slate-100 pb-2 last:border-0">
      <span className="text-slate-500">{label}</span>
      <span className="font-medium text-slate-800">{value}</span>
    </div>
  );
}
