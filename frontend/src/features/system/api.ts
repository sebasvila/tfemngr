import { api } from "../../api/client";
import { unwrap } from "../../api/request";

export const SYSTEM_INFO_URL = "/api/v1/system/info";

export async function getReadiness() {
  return unwrap(await api.GET("/health/ready"));
}

export async function getSystemInfo() {
  return unwrap(await api.GET(SYSTEM_INFO_URL));
}
