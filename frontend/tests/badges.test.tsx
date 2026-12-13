import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PriorityBadge, RiskBadge, StatusBadge } from "@/components/risk-badge";

describe("badges", () => {
  it("maps risk bands to readable labels", () => {
    render(<RiskBadge band="high" />);
    expect(screen.getByText("High risk")).toBeInTheDocument();
  });

  it("falls back for unknown risk bands", () => {
    render(<RiskBadge band="something-else" />);
    expect(screen.getByText("Unknown")).toBeInTheDocument();
  });

  it("renders case status and priority", () => {
    render(
      <>
        <StatusBadge status="pending_review" />
        <PriorityBadge priority="high" />
      </>,
    );
    expect(screen.getByText("pending review")).toBeInTheDocument();
    expect(screen.getByText("high")).toBeInTheDocument();
  });
});
