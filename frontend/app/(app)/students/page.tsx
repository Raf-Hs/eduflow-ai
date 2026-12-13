"use client";

import { Search } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { RiskBadge, StatusBadge } from "@/components/risk-badge";
import { ErrorState, LoadingState, PageHeader } from "@/components/states";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useApi } from "@/hooks/use-api";
import { formatNumber, formatScore } from "@/lib/utils";
import { api } from "@/services/api";
import type { StudentsPage } from "@/services/types";

export default function StudentsPage() {
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [module, setModule] = useState("");
  const [risk, setRisk] = useState("");
  const [page, setPage] = useState(1);

  const { data, error, loading, reload } = useApi<StudentsPage>(
    () =>
      api.students({
        search: search || undefined,
        module: module || undefined,
        risk_band: risk || undefined,
        page,
        page_size: 20,
      }),
    [search, module, risk, page],
  );

  return (
    <div>
      <PageHeader
        title="Students"
        description="Searchable directory of OULAD enrollments with academic, engagement and risk indicators. Student identifiers are pseudonymous."
      />

      <form
        className="mb-4 flex flex-col gap-2 rounded-lg border border-slate-200 bg-white p-3 sm:flex-row sm:items-center"
        onSubmit={(event) => {
          event.preventDefault();
          setPage(1);
          setSearch(searchInput);
        }}
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden />
          <Input
            className="pl-9"
            placeholder="Search by student id or enrollment id…"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
          />
        </div>
        <Select
          className="sm:w-40"
          value={module}
          onChange={(event) => {
            setModule(event.target.value);
            setPage(1);
          }}
          aria-label="Filter by module"
        >
          <option value="">All modules</option>
          {(data?.filters.modules ?? []).map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </Select>
        <Select
          className="sm:w-40"
          value={risk}
          onChange={(event) => {
            setRisk(event.target.value);
            setPage(1);
          }}
          aria-label="Filter by risk band"
        >
          <option value="">All risk bands</option>
          <option value="high">High risk</option>
          <option value="medium">Medium risk</option>
          <option value="low">Low risk</option>
        </Select>
        <Button type="submit">Search</Button>
      </form>

      {loading ? <LoadingState /> : null}
      {error ? <ErrorState message={error} onRetry={reload} /> : null}

      {data ? (
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Student</TableHead>
                <TableHead>Module</TableHead>
                <TableHead>Weighted score</TableHead>
                <TableHead>Early assessments</TableHead>
                <TableHead>60-day clicks</TableHead>
                <TableHead>Risk</TableHead>
                <TableHead>Success</TableHead>
                <TableHead>Historical outcome</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((row) => (
                <TableRow key={String(row.enrollment_id)}>
                  <TableCell>
                    <Link
                      className="font-medium text-navy-700 hover:underline"
                      href={`/students/${row.id_student}`}
                    >
                      {row.id_student}
                    </Link>
                    <span className="ml-2 text-[11px] text-slate-400">
                      {row.enrollment_id}
                    </span>
                  </TableCell>
                  <TableCell>
                    {row.code_module} · {row.code_presentation}
                  </TableCell>
                  <TableCell>{formatScore(row.weighted_score)}</TableCell>
                  <TableCell>{formatNumber(row.early_assessments_submitted)}</TableCell>
                  <TableCell>{formatNumber(row.clicks_first_60)}</TableCell>
                  <TableCell>
                    <RiskBadge band={row.rule_risk_band} />
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={String(row.success_band)} />
                  </TableCell>
                  <TableCell className="text-slate-500">
                    {row.historical_final_result}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <div className="flex items-center justify-between border-t border-slate-100 px-4 py-3 text-xs text-slate-500">
            <span>
              {formatNumber(data.total)} enrollments · page {data.page} of {data.pages}
            </span>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((value) => Math.max(1, value - 1))}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= data.pages}
                onClick={() => setPage((value) => value + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
