import { describe, expect, it } from "vitest";
import { formatNumber, formatPercent, formatScore, renderValue, titleCase } from "@/lib/utils";

describe("formatting helpers", () => {
  it("formats percentages from fractions", () => {
    expect(formatPercent(0.312)).toBe("31.2%");
    expect(formatPercent(null)).toBe("—");
  });

  it("formats numbers and scores", () => {
    expect(formatNumber(32593)).toBe("32,593");
    expect(formatScore(69.73)).toBe("69.7");
    expect(formatScore(undefined)).toBe("—");
  });

  it("humanizes field names", () => {
    expect(titleCase("early_mean_score")).toBe("Early Mean Score");
  });

  it("renders null, booleans and arrays safely", () => {
    expect(renderValue(null)).toBe("—");
    expect(renderValue(true)).toBe("Yes");
    expect(renderValue(["a", "b"])).toBe("a, b");
  });
});
