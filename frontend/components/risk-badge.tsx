import { Badge } from "@/components/ui/badge";

const MAP: Record<string, { tone: "success" | "warning" | "danger" | "default"; label: string }> = {
  low: { tone: "success", label: "Low risk" },
  medium: { tone: "warning", label: "Medium risk" },
  high: { tone: "danger", label: "High risk" },
  unknown: { tone: "default", label: "Unknown" },
};

export function RiskBadge({ band }: { band?: string | null }) {
  const entry = MAP[(band ?? "unknown").toLowerCase()] ?? MAP.unknown;
  return <Badge tone={entry.tone}>{entry.label}</Badge>;
}

const STATUS_TONES: Record<string, "success" | "warning" | "danger" | "info" | "default"> = {
  approved: "success",
  rejected: "danger",
  pending_review: "warning",
  open: "warning",
  in_review: "info",
  completed: "success",
  running: "info",
  failed: "danger",
  generating: "info",
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <Badge tone={STATUS_TONES[status] ?? "default"}>
      {status.replace(/_/g, " ")}
    </Badge>
  );
}

export function PriorityBadge({ priority }: { priority: string }) {
  const tone = priority === "high" ? "danger" : priority === "medium" ? "warning" : "success";
  return <Badge tone={tone}>{priority}</Badge>;
}
