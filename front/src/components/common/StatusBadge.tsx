type StatusBadgeProps = {
  label: string;
  tone?: "neutral" | "ok" | "warn" | "error" | "accent";
};

export function StatusBadge({ label, tone = "neutral" }: StatusBadgeProps): JSX.Element {
  return <span className={`status-badge status-${tone}`}>{label}</span>;
}
