import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";

type OutboxStatus = components["schemas"]["OutboxStatus"];
type EmailLocale = components["schemas"]["EmailLocale"];

export async function listOutboxEvents({
  status = "",
  limit = 25,
  offset = 0,
}: {
  status?: OutboxStatus | "";
  limit?: number;
  offset?: number;
}) {
  return unwrap(
    await api.GET("/api/v1/admin/outbox/events", {
      params: {
        query: {
          status: status || undefined,
          limit,
          offset,
        },
      },
    }),
  );
}

export async function queueTestEmail(recipient: string, locale: EmailLocale) {
  return unwrap(
    await api.POST("/api/v1/admin/outbox/test-email", {
      body: { recipient: recipient.trim(), locale },
    }),
  );
}

export async function retryOutboxEvent(eventId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/admin/outbox/events/{event_id}/retry", {
      params: { path: { event_id: eventId } },
    }),
  );
}
