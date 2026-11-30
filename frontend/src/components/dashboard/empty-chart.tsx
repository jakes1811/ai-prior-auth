export function EmptyChart({ label = "No data available" }: { label?: string }) {
  return <div className="grid h-56 place-items-center rounded-lg border border-dashed text-sm text-slate-500 dark:text-slate-400">{label}</div>;
}
