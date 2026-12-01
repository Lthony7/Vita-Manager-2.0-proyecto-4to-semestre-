import { apiRequest, type ApiRequestOptions } from "./apiClient";

export type PlatformRole = "administrator" | "auditor";
export interface PlatformProfile {
  user_id: string;
  email: string;
  full_name: string;
  role: PlatformRole;
}
export interface PlatformAccessRecord extends PlatformProfile {
  is_active: boolean;
  user_active: boolean;
}
export interface PlatformCompany {
  id: string;
  legal_name: string;
  trade_name: string | null;
  status: "active" | "suspended";
  branches: number;
  active_memberships: number;
}
export interface PlatformAudit {
  id: string;
  actor_name: string | null;
  source: "api" | "operator_cli";
  action: string;
  entity_id: string;
  reason: string;
  details: {
    before?: { role: PlatformRole; is_active: boolean } | null;
    after?: { role: PlatformRole; is_active: boolean };
  };
  created_at: string;
}
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
export function platformRequest<T>(
  path: string,
  accessToken?: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  return apiRequest<T>(`/platform${path}`, {
    ...options,
    accessToken,
    sessionScope: "platform",
  });
}
