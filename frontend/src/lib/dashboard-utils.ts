import type { DashboardMetric } from "@/lib/api";

export function formatDashboardMetric(metric: DashboardMetric | undefined): string {
  if (metric?.value === null || metric?.value === undefined) return "No data available";
  return metric.value.toLocaleString();
}
