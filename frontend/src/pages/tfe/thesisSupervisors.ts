type SupervisorLike = { role: string };

const SUPERVISOR_ORDER: Record<string, number> = {
  ADVISOR: 0,
  TUTOR: 0,
  CO_ADVISOR: 1,
  EXTERNAL_ADVISOR: 2,
};

/**
 * Sort supervisors by role and number repeated roles within their own group.
 * Two co-advisors become 1 and 2, even when an advisor appears first.
 */
export function orderedSupervisors<T extends SupervisorLike>(
  supervisors: T[],
): { supervisor: T; number: number | null }[] {
  const sorted = [...supervisors].sort(
    (left, right) =>
      (SUPERVISOR_ORDER[left.role] ?? 99) - (SUPERVISOR_ORDER[right.role] ?? 99),
  );
  const totalByRole = new Map<string, number>();
  for (const supervisor of sorted) {
    totalByRole.set(supervisor.role, (totalByRole.get(supervisor.role) ?? 0) + 1);
  }
  const seenByRole = new Map<string, number>();
  return sorted.map((supervisor) => {
    const seen = (seenByRole.get(supervisor.role) ?? 0) + 1;
    seenByRole.set(supervisor.role, seen);
    return {
      supervisor,
      number: (totalByRole.get(supervisor.role) ?? 0) > 1 ? seen : null,
    };
  });
}
