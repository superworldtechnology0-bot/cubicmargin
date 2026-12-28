export function Loading({ label = "Opening workspace…" }: { label?: string }) {
  return (
    <div className="wrap-app panel" aria-busy="true" role="status">
      <p className="text-sm font-medium text-slate-600">{label}</p>
      <div
        aria-hidden="true"
        className="mt-5 grid gap-4 motion-safe:animate-pulse"
      >
        <div className="h-6 rounded-md bg-slate-100 w-2/3" />
        <div className="h-3 rounded-md bg-slate-100" />
        <div className="h-3 rounded-md bg-slate-100 w-5/6" />
      </div>
    </div>
  );
}
