"use client";

import { Download, FilePlus2, Eye } from "lucide-react";
import { useState } from "react";
import { StatusBadge } from "@/components/risk-badge";
import { DataTable } from "@/components/data-table";
import { EmptyState, ErrorState, LoadingState, PageHeader } from "@/components/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useApi } from "@/hooks/use-api";
import { api } from "@/services/api";
import type { ReportItem, Row } from "@/services/types";

const REPORT_TYPES = [
  { value: "institutional", label: "Institutional overview" },
  { value: "academic_performance", label: "Academic performance" },
  { value: "dropout_risk", label: "Dropout risk" },
  { value: "student", label: "Student profile (requires student id)" },
];

export default function ReportsPage() {
  const reports = useApi<ReportItem[]>(() => api.reports(), []);
  const [reportType, setReportType] = useState("institutional");
  const [format, setFormat] = useState("pdf");
  const [studentId, setStudentId] = useState("");
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [preview, setPreview] = useState<Row | null>(null);

  async function generate() {
    setBusy(true);
    setFeedback(null);
    try {
      const report = await api.generateReport({
        report_type: reportType,
        format,
        title: title || undefined,
        parameters:
          reportType === "student" && studentId ? { student_id: Number(studentId) } : {},
      });
      setFeedback(`Generated "${report.title}" (${report.format.toUpperCase()}).`);
      setTitle("");
      await reports.reload();
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Generation failed");
    } finally {
      setBusy(false);
    }
  }

  async function download(report: ReportItem) {
    try {
      await api.downloadReport(report.id, `eduflow-${report.report_type}-${report.id}.${report.format}`);
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Download failed");
    }
  }

  async function showPreview(report: ReportItem) {
    try {
      setPreview(await api.previewReport(report.id));
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Preview failed");
    }
  }

  return (
    <div>
      <PageHeader
        title="Reports"
        description="Generate CSV or PDF reports from real analytical data. Files are stored server-side and every report is tied to the authenticated author."
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Generate a report</CardTitle>
            <CardDescription>Sources: Gold analytical tables</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1.5">
              <Label htmlFor="report-type">Report type</Label>
              <Select
                id="report-type"
                value={reportType}
                onChange={(event) => setReportType(event.target.value)}
              >
                {REPORT_TYPES.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="format">Format</Label>
              <Select id="format" value={format} onChange={(event) => setFormat(event.target.value)}>
                <option value="pdf">PDF</option>
                <option value="csv">CSV</option>
              </Select>
            </div>
            {reportType === "student" ? (
              <div className="space-y-1.5">
                <Label htmlFor="student-id">Student id</Label>
                <Input
                  id="student-id"
                  inputMode="numeric"
                  value={studentId}
                  onChange={(event) => setStudentId(event.target.value.replace(/\D/g, ""))}
                  placeholder="e.g. 11391"
                />
              </div>
            ) : null}
            <div className="space-y-1.5">
              <Label htmlFor="title">Title (optional)</Label>
              <Input
                id="title"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Custom report title"
              />
            </div>
            <Button className="w-full" onClick={generate} disabled={busy}>
              <FilePlus2 className="h-4 w-4" aria-hidden />
              {busy ? "Generating…" : "Generate report"}
            </Button>
            {feedback ? <p className="text-xs text-slate-500">{feedback}</p> : null}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Recent reports</CardTitle>
            <CardDescription>Stored artifacts with download and preview</CardDescription>
          </CardHeader>
          <CardContent>
            {reports.loading ? <LoadingState /> : null}
            {reports.error ? <ErrorState message={reports.error} onRetry={reports.reload} /> : null}
            {reports.data && reports.data.length === 0 ? (
              <EmptyState label="No reports generated yet." />
            ) : null}
            {reports.data && reports.data.length > 0 ? (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Title</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Format</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {reports.data.map((report) => (
                    <TableRow key={report.id}>
                      <TableCell className="font-medium text-slate-800">{report.title}</TableCell>
                      <TableCell>{report.report_type}</TableCell>
                      <TableCell className="uppercase">{report.format}</TableCell>
                      <TableCell>
                        <StatusBadge status={report.status} />
                      </TableCell>
                      <TableCell className="text-slate-500">
                        {new Date(report.created_at).toLocaleString()}
                      </TableCell>
                      <TableCell>
                        <div className="flex justify-end gap-1">
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => showPreview(report)}
                            title="Preview"
                          >
                            <Eye className="h-3.5 w-3.5" aria-hidden />
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => download(report)}
                            title="Download"
                          >
                            <Download className="h-3.5 w-3.5" aria-hidden />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : null}

            {preview ? (
              <div className="mt-4 rounded-lg border border-slate-200 p-3">
                <div className="mb-2 flex items-center justify-between">
                  <p className="text-xs font-semibold text-slate-700">Preview</p>
                  <Button size="sm" variant="ghost" onClick={() => setPreview(null)}>
                    Close
                  </Button>
                </div>
                <p className="mb-2 text-xs text-slate-500">{String(preview.summary ?? "")}</p>
                {Array.isArray(preview.rows) && preview.rows.length > 0 ? (
                  <DataTable rows={preview.rows as Row[]} maxRows={10} />
                ) : (
                  <p className="text-xs text-slate-400">
                    {String(preview.note ?? "No tabular preview available.")}
                  </p>
                )}
              </div>
            ) : null}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
