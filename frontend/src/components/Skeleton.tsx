// Grey pulsing block shown while data loads, so the layout doesn't jump.
export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-lg bg-[var(--color-border)] ${className}`} />;
}
