import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";

type DefenceCallList = components["schemas"]["DefenceCallList"];
type RoomList = components["schemas"]["RoomList"];
type DefenceSlotPatternList =
  components["schemas"]["DefenceSlotPatternList"];
type DefenceSlotPatternCreate =
  components["schemas"]["DefenceSlotPatternCreate"];
type DefenceSlotList = components["schemas"]["DefenceSlotList"];
type RoomBlackoutList = components["schemas"]["RoomBlackoutList"];
type RoomBlackoutCreate = components["schemas"]["RoomBlackoutCreate"];

export async function listCallsForSlots(): Promise<DefenceCallList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function listRoomsForSlots(): Promise<RoomList> {
  return unwrap(
    await api.GET("/api/v1/rooms", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function getSlotPattern(
  callId: string,
): Promise<DefenceSlotPatternList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls/{call_id}/slot-patterns", {
      params: { path: { call_id: callId } },
    }),
  );
}

export async function upsertSlotPattern(
  callId: string,
  body: DefenceSlotPatternCreate,
): Promise<components["schemas"]["DefenceSlotPatternRead"]> {
  return unwrap(
    await api.POST("/api/v1/defence-calls/{call_id}/slot-patterns", {
      params: { path: { call_id: callId } },
      body,
    }),
  );
}

export async function listSlots(
  callId: string,
  slotDate?: string,
): Promise<DefenceSlotList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls/{call_id}/slots", {
      params: {
        path: { call_id: callId },
        query: { limit: 100, offset: 0, slot_date: slotDate },
      },
    }),
  );
}

export async function listBlackouts(callId: string): Promise<RoomBlackoutList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls/{call_id}/blackouts", {
      params: { path: { call_id: callId }, query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function createBlackouts(
  callId: string,
  body: RoomBlackoutCreate,
): Promise<RoomBlackoutList> {
  return unwrap(
    await api.POST("/api/v1/defence-calls/{call_id}/blackouts", {
      params: { path: { call_id: callId } },
      body,
    }),
  );
}

export async function releaseBlackout(
  callId: string,
  blackoutId: string,
): Promise<void> {
  return unwrapVoid(
    await api.POST(
      "/api/v1/defence-calls/{call_id}/blackouts/{blackout_id}/release",
      {
        params: { path: { call_id: callId, blackout_id: blackoutId } },
      },
    ),
  );
}
