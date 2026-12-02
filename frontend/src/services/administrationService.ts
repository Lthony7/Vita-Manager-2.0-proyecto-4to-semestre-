import { apiRequest } from "./apiClient";

export interface PermissionOption {
  code: string;
  name: string;
  description: string | null;
}

export interface BranchOption {
  id: string;
  name: string;
  code: string;
}

export interface RoleRecord {
  id: string;
  code: string;
  name: string;
  description: string | null;
  permission_codes: string[];
  permission_names: string[];
  is_system: boolean;
}

export interface UserRecord {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  status: "active" | "suspended";
  role_ids: string[];
  role_names: string[];
  branch_ids: string[];
  branch_names: string[];
  created_at: string;
}

export interface UserCreateInput {
  email: string;
  full_name: string;
  password: string;
  role_ids: string[];
  branch_ids: string[];
}

export function listUsers(token: string): Promise<UserRecord[]> {
  return apiRequest("/administration/users", { accessToken: token });
}

export function createUser(
  token: string,
  payload: UserCreateInput,
): Promise<UserRecord> {
  return apiRequest("/administration/users", {
    method: "POST",
    accessToken: token,
    body: payload,
  });
}

export function updateUser(
  token: string,
  id: string,
  payload: Partial<Pick<UserRecord, "status" | "role_ids" | "branch_ids">>,
): Promise<UserRecord> {
  return apiRequest(`/administration/users/${id}`, {
    method: "PATCH",
    accessToken: token,
    body: payload,
  });
}

export function listRoles(token: string): Promise<RoleRecord[]> {
  return apiRequest("/administration/roles", { accessToken: token });
}

export function listPermissions(token: string): Promise<PermissionOption[]> {
  return apiRequest("/administration/permissions", { accessToken: token });
}

export function listBranches(token: string): Promise<BranchOption[]> {
  return apiRequest("/administration/branches", { accessToken: token });
}

export function saveRole(
  token: string,
  payload: { name: string; description: string; permission_codes: string[] },
  id?: string,
): Promise<RoleRecord> {
  return apiRequest(
    id ? `/administration/roles/${id}` : "/administration/roles",
    {
      method: id ? "PUT" : "POST",
      accessToken: token,
      body: payload,
    },
  );
}

export function deleteRole(token: string, id: string): Promise<void> {
  return apiRequest(`/administration/roles/${id}`, {
    method: "DELETE",
    accessToken: token,
  });
}
