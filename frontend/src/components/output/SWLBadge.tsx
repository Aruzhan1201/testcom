interface SWLBadgeProps {
  value: number;
}

export function SWLBadge({ value }: SWLBadgeProps) {
  return (
    <div className="inline-flex border border-black px-3 py-1 text-[11px] uppercase">
      SWL: {value.toFixed(3)} Te
    </div>
  );
}
