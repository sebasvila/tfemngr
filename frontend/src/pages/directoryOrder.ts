type NamedPerson = {
  display_name: string;
  email: string | null;
};

/** Alphabetical by the name the Directory actually shows. */
export function sortDirectoryPeople<T extends NamedPerson>(
  people: T[],
  locale: "ca" | "en",
): T[] {
  return [...people].sort(
    (left, right) =>
      left.display_name.localeCompare(right.display_name, locale) ||
      (left.email ?? "").localeCompare(right.email ?? "", locale),
  );
}
