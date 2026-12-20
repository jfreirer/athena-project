/** How similar an item is, as a small bar with its percentage. */
export function SimilarityBar({ value }: { value: number }) {
  const percent = Math.round(value * 100)
  return (
    <div className="flex shrink-0 items-center gap-2 text-[0.625rem] text-muted-foreground tabular-nums">
      <div
        className="h-1.5 w-16 overflow-hidden rounded-full bg-muted"
        role="meter"
        aria-label="Parecido"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
      >
        <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
      </div>
      {percent}%
    </div>
  )
}
