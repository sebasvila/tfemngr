import type { RecordStatus } from "../../features/foundation/api";

export function toDateTimeInput(value: unknown): string {
  if (typeof value !== "string" || !value) {
    return "";
  }
  const parsed = new Date(value);
  const local = new Date(parsed.getTime() - parsed.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

export function statusTone(status: RecordStatus): string {
  return status === "ACTIVE" ? "status-badge-ok" : "status-badge-error";
}
