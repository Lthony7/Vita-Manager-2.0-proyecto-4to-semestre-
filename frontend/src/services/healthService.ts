import { apiGet } from "./apiClient";

export interface ReadinessResponse {
  status: "ready";
  database: "connected";
}

export function checkReadiness(): Promise<ReadinessResponse> {
  return apiGet<ReadinessResponse>("/system/health/ready");
}
