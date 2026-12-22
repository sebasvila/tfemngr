export type OverviewTab = "topics" | "theses";

export function overviewTabFromSearch(
  searchParams: URLSearchParams,
): OverviewTab {
  return searchParams.get("tab") === "theses" ? "theses" : "topics";
}

export function overviewHref(tab: OverviewTab): string {
  return tab === "theses" ? "/overview?tab=theses" : "/overview";
}

export function overviewOriginFromSearch(
  searchParams: URLSearchParams,
): OverviewTab | null {
  if (searchParams.get("from") !== "overview") return null;
  return overviewTabFromSearch(searchParams);
}

export function withOverviewOrigin(path: string, tab: OverviewTab): string {
  const separator = path.includes("?") ? "&" : "?";
  return `${path}${separator}from=overview${
    tab === "theses" ? "&tab=theses" : ""
  }`;
}
