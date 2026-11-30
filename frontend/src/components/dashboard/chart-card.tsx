import type { ReactNode } from "react";

export function ChartCard({ title, children }: { title: string; children: ReactNode }) {
  return <section className="rounded-xl border bg-white p-5 shadow-sm dark:bg-slate-900" aria-label={title}>
    <h2 className="mb-4 text-sm font-semibold text-slate-800 dark:text-slate-100">{title}</h2>{children}
  </section>;
}
