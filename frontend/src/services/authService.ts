import { apiRequest } from "./apiClient";

export interface MembershipOption {
  membership_id: string;
  company_id: string;
  company_name: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
}

export interface TenantProfile {
  user_id: string;
  email: string;
  full_name: string;
  membership_id: string;
  company_id: string;
  company_name: string;
  role_codes: string[];
  permissions: string[];
  branch_ids: string[];
}

export type LoginResult = TokenResponse | MembershipOption[];

export function login(
  email: string,
  password: string,
  membershipId?: string,
): Promise<LoginResult> {
  return apiRequest("/auth/token", {
    method: "POST",
    body: {
      email,
      password,
      ...(membershipId ? { membership_id: membershipId } : {}),
    },
  });
}

export function getProfile(accessToken: string): Promise<TenantProfile> {
  return apiRequest("/auth/me", { accessToken });
}

export function isMembershipChoice(
  value: LoginResult,
): value is MembershipOption[] {
  return Array.isArray(value);
}
