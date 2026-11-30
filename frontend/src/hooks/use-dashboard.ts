import { useQuery } from "@tanstack/react-query";
import { getDashboard } from "@/lib/api";

export function useDashboard(accessToken: string | null, query = "") {
  return useQuery({ queryKey: ["dashboard", query], queryFn: () => getDashboard(accessToken!, query), enabled: Boolean(accessToken) });
}
