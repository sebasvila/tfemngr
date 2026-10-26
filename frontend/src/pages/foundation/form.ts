export type FormValue = string | boolean | string[];
export type FormValues = Record<string, FormValue>;

export function asString(values: FormValues, name: string): string {
  const value = values[name];
  return typeof value === "string" ? value : "";
}

export function asBoolean(values: FormValues, name: string): boolean {
  return values[name] === true;
}

export function asArray(values: FormValues, name: string): string[] {
  const value = values[name];
  return Array.isArray(value) ? value : [];
}
