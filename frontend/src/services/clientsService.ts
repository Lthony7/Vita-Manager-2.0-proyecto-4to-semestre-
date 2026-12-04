import { apiRequest } from "./apiClient";

export type DocumentType = "cedula" | "ruc" | "passport" | "other";

export interface ClientRecord {
  id: string;
  document_type: DocumentType | null;
  document_number: string | null;
  full_name: string;
  email: string | null;
  phone: string | null;
  address: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ClientInput {
  document_type: DocumentType | null;
  document_number: string | null;
  full_name: string;
  email: string | null;
  phone: string | null;
  address: string | null;
}

export interface ClientPage {
  items: ClientRecord[];
  total: number;
  page: number;
  page_size: number;
}

export function listClients(
  token: string,
  search = "",
  page = 1,
  state = "active",
): Promise<ClientPage> {
  const query = new URLSearchParams({ page: String(page), page_size: "20" });
  query.set("state", state);
  if (search.trim()) query.set("search", search.trim());
  return apiRequest(`/clients?${query}`, { accessToken: token });
}

export function saveClient(
  token: string,
  input: ClientInput,
  clientId?: string,
): Promise<ClientRecord> {
  return apiRequest(clientId ? `/clients/${clientId}` : "/clients", {
    method: clientId ? "PUT" : "POST",
    accessToken: token,
    body: input,
  });
}

export function deactivateClient(
  token: string,
  clientId: string,
): Promise<void> {
  return apiRequest(`/clients/${clientId}`, {
    method: "DELETE",
    accessToken: token,
  });
}
