export type PagedResponse<T> = {
  items: T[];
  total: number;
  offset: number;
};

export function nextPageOffset(page: PagedResponse<unknown>): number | undefined {
  if (page.items.length === 0) return undefined;
  if (page.offset + page.items.length >= page.total) return undefined;
  return page.offset + page.items.length;
}
