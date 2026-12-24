import type { QueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import { downloadFile, unwrap } from "../../api/request";
import type { components } from "../../api/schema";

type SchedulingRunCreate = components["schemas"]["SchedulingRunCreate"];
type SchedulingRunConfirm = components["schemas"]["SchedulingRunConfirm"];
type AppointmentConfirm = components["schemas"]["AppointmentConfirm"];
type AppointmentMove = components["schemas"]["AppointmentMove"];
type AppointmentReschedule = components["schemas"]["AppointmentReschedule"];
type AppointmentCancel = components["schemas"]["AppointmentCancel"];
type AppointmentTargetSlotList =
  components["schemas"]["AppointmentTargetSlotList"];
type DefenceCallList = components["schemas"]["DefenceCallList"];
type SchedulingRunList = components["schemas"]["SchedulingRunList"];
type SchedulingRunRead = components["schemas"]["SchedulingRunRead"];
type SchedulingConsoleRead = components["schemas"]["SchedulingConsoleRead"];
type DefenceAppointmentList = components["schemas"]["DefenceAppointmentList"];
type DefenceAppointmentRead = components["schemas"]["DefenceAppointmentRead"];
type MyDefenceAppointmentList =
  components["schemas"]["MyDefenceAppointmentList"];
type SchedulingRunStatus = components["schemas"]["SchedulingRunStatus"];
type DefenceAppointmentState = components["schemas"]["DefenceAppointmentState"];
type RoomList = components["schemas"]["RoomList"];

export async function listCallsForScheduling(): Promise<DefenceCallList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function getSchedulingConsole(): Promise<SchedulingConsoleRead> {
  return unwrap(await api.GET("/api/v1/scheduling-console"));
}

export async function listCallsForSchedulingWithConsole(
  queryClient: QueryClient,
): Promise<DefenceCallList> {
  const data = await getSchedulingConsole();
  queryClient.setQueryData(["scheduling", "rooms"], data.rooms);
  if (data.default_call_id) {
    queryClient.setQueryData(
      ["scheduling", "runs", data.default_call_id, "", 0],
      data.runs,
    );
    queryClient.setQueryData(
      [
        "scheduling",
        "appointments",
        data.default_call_id,
        "",
        "",
        "",
        0,
      ],
      data.appointments,
    );
  }
  return data.calls;
}

export async function prefetchSchedulingConsole(
  queryClient: QueryClient,
): Promise<void> {
  await queryClient.prefetchQuery({
    queryKey: ["scheduling", "calls"],
    queryFn: () => listCallsForSchedulingWithConsole(queryClient),
  });
}

export async function listSchedulingRuns(
  callId: string,
  status?: SchedulingRunStatus,
  { limit = 50, offset = 0 }: { limit?: number; offset?: number } = {},
): Promise<SchedulingRunList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls/{call_id}/scheduling-runs", {
      params: {
        path: { call_id: callId },
        query: { limit, offset, status },
      },
    }),
  );
}

export async function getSchedulingRun(
  runId: string,
): Promise<SchedulingRunRead> {
  return unwrap(
    await api.GET("/api/v1/scheduling-runs/{run_id}", {
      params: { path: { run_id: runId } },
    }),
  );
}

export async function createSchedulingRun(
  callId: string,
  body: SchedulingRunCreate,
): Promise<SchedulingRunRead> {
  return unwrap(
    await api.POST("/api/v1/defence-calls/{call_id}/scheduling-runs", {
      params: { path: { call_id: callId } },
      body,
    }),
  );
}

export async function confirmSchedulingRun(
  runId: string,
  version: number,
): Promise<SchedulingRunRead> {
  const body: SchedulingRunConfirm = { version };
  return unwrap(
    await api.POST("/api/v1/scheduling-runs/{run_id}/confirm", {
      params: { path: { run_id: runId } },
      body,
    }),
  );
}

export async function listRoomsForScheduling(): Promise<RoomList> {
  return unwrap(
    await api.GET("/api/v1/rooms", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function listCallAppointments(
  callId: string,
  filters: {
    state?: DefenceAppointmentState;
    slotDate?: string;
    roomId?: string;
    limit?: number;
    offset?: number;
  } = {},
): Promise<DefenceAppointmentList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls/{call_id}/appointments", {
      params: {
        path: { call_id: callId },
        query: {
          limit: filters.limit ?? 50,
          offset: filters.offset ?? 0,
          state: filters.state,
          slot_date: filters.slotDate,
          room_id: filters.roomId,
        },
      },
    }),
  );
}

export async function confirmAppointment(
  appointmentId: string,
  version: number,
): Promise<DefenceAppointmentRead> {
  const body: AppointmentConfirm = { version };
  return unwrap(
    await api.POST("/api/v1/defence-appointments/{appointment_id}/confirm", {
      params: { path: { appointment_id: appointmentId } },
      body,
    }),
  );
}

export async function moveAppointment(
  appointmentId: string,
  version: number,
  slotId: string,
  reason?: string,
): Promise<DefenceAppointmentRead> {
  const body: AppointmentMove = { version, slot_id: slotId, reason };
  return unwrap(
    await api.POST("/api/v1/defence-appointments/{appointment_id}/move", {
      params: { path: { appointment_id: appointmentId } },
      body,
    }),
  );
}

export async function rescheduleAppointment(
  appointmentId: string,
  version: number,
  slotId: string,
  reason: string,
): Promise<DefenceAppointmentRead> {
  const body: AppointmentReschedule = {
    version,
    slot_id: slotId,
    reason,
  };
  return unwrap(
    await api.POST("/api/v1/defence-appointments/{appointment_id}/reschedule", {
      params: { path: { appointment_id: appointmentId } },
      body,
    }),
  );
}

export async function cancelAppointment(
  appointmentId: string,
  version: number,
  reason: string,
): Promise<DefenceAppointmentRead> {
  const body: AppointmentCancel = { version, reason };
  return unwrap(
    await api.POST("/api/v1/defence-appointments/{appointment_id}/cancel", {
      params: { path: { appointment_id: appointmentId } },
      body,
    }),
  );
}

export async function listAppointmentTargetSlots(
  appointmentId: string,
  params: { slotDate?: string; limit?: number; offset?: number } = {},
): Promise<AppointmentTargetSlotList> {
  return unwrap(
    await api.GET("/api/v1/defence-appointments/{appointment_id}/target-slots", {
      params: {
        path: { appointment_id: appointmentId },
        query: {
          slot_date: params.slotDate || undefined,
          limit: params.limit ?? 50,
          offset: params.offset ?? 0,
        },
      },
    }),
  );
}

export async function listMyDefenceAppointments(): Promise<MyDefenceAppointmentList> {
  return unwrap(
    await api.GET("/api/v1/me/defence-appointments", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function listMyDefenceAgenda(): Promise<MyDefenceAppointmentList> {
  return unwrap(
    await api.GET("/api/v1/me/defence-agenda", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function downloadMyDefenceAgenda(): Promise<void> {
  await downloadFile("/api/v1/me/defence-agenda.ics", "tfe-duty-agenda.ics");
}

export async function getMyTermCalendar(): Promise<
  components["schemas"]["StudentTermCalendarRead"]
> {
  return unwrap(await api.GET("/api/v1/me/term-calendar"));
}
