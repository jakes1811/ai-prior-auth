import { describe, expect, it } from "vitest";
import { formatDashboardMetric } from "./dashboard-utils";

describe("formatDashboardMetric", () => {
  it("uses an explicit empty state when a metric is unavailable", () => {
    expect(formatDashboardMetric({ label: "Average Processing Time", value: null })).toBe("No data available");
  });

  it("formats real numeric values", () => {
    expect(formatDashboardMetric({ label: "Documents Uploaded", value: 1200 })).toBe("1,200");
  });
});
