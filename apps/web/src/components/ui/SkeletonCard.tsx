export function SkeletonCard() {
  return (
    <div className="rounded-md border border-border bg-surface-1 p-5 space-y-4 animate-pulse" aria-hidden="true">
      <div className="flex items-center gap-3">
        <div className="h-9 w-9 rounded-sm bg-surface-2" />
        <div className="space-y-1.5 flex-1">
          <div className="h-3 w-32 rounded bg-surface-2" />
          <div className="h-2.5 w-24 rounded bg-surface-2" />
        </div>
      </div>
      <div className="space-y-2">
        <div className="h-4 w-11/12 rounded bg-surface-2" />
        <div className="h-4 w-3/4 rounded bg-surface-2" />
      </div>
      <div className="flex gap-2">
        <div className="h-5 w-20 rounded bg-surface-2" />
        <div className="h-5 w-16 rounded bg-surface-2" />
      </div>
      <div className="pt-3 border-t border-border flex items-center justify-between">
        <div className="h-7 w-28 rounded bg-surface-2" />
        <div className="h-8 w-8 rounded bg-surface-2" />
      </div>
    </div>
  );
}
