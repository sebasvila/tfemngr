import type { ReactNode } from "react";

export function ReadOnlyText({
  children,
  className = "readonly-text",
}: {
  children: ReactNode;
  className?: string;
}) {
  return <span className={className}>{children}</span>;
}

export function ReadOnlyNote({
  content,
  label,
  fallback,
  className = "readonly-note",
}: {
  content: string | null | undefined;
  label?: ReactNode;
  fallback?: ReactNode;
  className?: string;
}) {
  return (
    <div className="approval-readonly">
      {label ? <p className="readonly-label">{label}</p> : null}
      <p className={className}>
        {content?.length ? content : (fallback ?? "—")}
      </p>
    </div>
  );
}
