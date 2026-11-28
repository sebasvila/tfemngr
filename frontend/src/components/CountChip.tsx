/** Neutral count metadata. Render it beside the title it counts; panel headings use TitleWithCount. */
export function CountChip({ count }: { count: number }) {
  return <span className="count-chip">{count}</span>;
}
