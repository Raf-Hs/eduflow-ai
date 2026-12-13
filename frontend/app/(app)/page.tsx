"use client";

import {
  Activity,
  AlertTriangle,
  GraduationCap,
  TrendingDown,
  Users,
} from "lucide-react";
import { RiskDonut, TrendLine } from "@/components/charts";
import { DataTable } from "@/components/data-table";
import { ErrorState, LoadingState, PageHeader } from "@/components/states";
import { StatCard } from "@/components/stat-card";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useApi } from "@/hooks/use-api";
import { formatNumber, formatPercent, formatScore } from "@/lib/utils";
import { api } from "@/services/api";
import type { Overview } from "@/services/types";

export default function DashboardPage() {
  const { data, error, loading, reload } = useApi<Overview>(() => api.overview(), []);

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description="Academic operations overview derived from the OULAD dataset. Historical outcomes describe past cohorts; they are not live institutional metrics."
      />
      {loading ? <LoadingState /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}
      {data ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Enrolled students"
              value={formatNumber(data.totals.unique_students)}
              hint={`${formatNumber(data.totals.enrollments)} enrollments · ${data.totals.modules} modules`}
              icon={Users}
            />
            <StatCard
              label="Requiring attention"
              value={formatNumber(data.students_requiring_attention)}
              hint="High rule-based risk band"
              icon={AlertTriangle}
              tone="rose"
            />
            <StatCard
              label="Avg academic performance"
              value={formatScore(data.average_academic_performance)}
              hint="Weighted assessment score (0–100)"
              icon={GraduationCap}
              tone="emerald"
            />
            <StatCard
              label="Historical withdrawal"
              value={formatPercent(data.historical_withdrawal_rate)}
              hint="OULAD recorded outcome, past cohorts"
              icon={TrendingDown}
              tone="amber"
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <CardTitle>Risk distribution</CardTitle>
                <CardDescription>Rule-based academic risk bands</CardDescription>
              </CardHeader>
              <CardContent>
                <RiskDonut data={data.risk_distribution} />
              </CardContent>
            </Card>
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Academic performance by presentation</CardTitle>
                <CardDescription>Mean weighted score across module presentations</CardDescription>
              </CardHeader>
              <CardContent>
                <TrendLine
                  data={data.performance_trend}
                  xKey="code_presentation"
                  series={[{ key: "mean_score", label: "Mean score", color: "#1e3a8a" }]}
                />
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <CardTitle>Engagement snapshot</CardTitle>
                <CardDescription>First 60 days of VLE activity</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                  <span className="text-slate-500">Avg clicks</span>
                  <span className="font-medium">
                    {formatNumber(data.average_early_engagement_clicks)}
                  </span>
                </div>
                <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                  <span className="text-slate-500">Avg active days</span>
                  <span className="font-medium">{formatNumber(data.average_active_days)}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500">Presentations</span>
                  <span className="font-medium">{data.totals.presentations}</span>
                </div>
                <p className="flex items-start gap-2 rounded-md bg-slate-50 p-3 text-[11px] leading-relaxed text-slate-500">
                  <Activity className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
                  {data.note}
                </p>
              </CardContent>
            </Card>
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Module presentations</CardTitle>
                <CardDescription>Enrollment, performance and historical withdrawal</CardDescription>
              </CardHeader>
              <CardContent>
                <DataTable
                  rows={data.courses}
                  columns={[
                    "code_module",
                    "code_presentation",
                    "enrolled_students",
                    "mean_weighted_score",
                    "withdrawal_rate",
                    "pass_rate",
                  ]}
                  maxRows={12}
                />
              </CardContent>
            </Card>
          </div>
        </div>
      ) : null}
    </div>
  );
}
