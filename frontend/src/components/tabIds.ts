export function tabId(id: string, value: string): string {
  return `${id}-tab-${value}`;
}

export function tabPanelProps(
  id: string,
  value: string,
  panelId = `${id}-panel`,
) {
  return {
    role: "tabpanel" as const,
    id: panelId,
    "aria-labelledby": tabId(id, value),
  };
}
