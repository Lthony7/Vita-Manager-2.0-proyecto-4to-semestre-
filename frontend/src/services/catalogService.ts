import { apiRequest } from "./apiClient";

export interface CategoryRecord {
  id: string;
  name: string;
  is_active: boolean;
}

export interface SupplierInput {
  name: string;
  tax_id: string | null;
  email: string | null;
  phone: string | null;
  address: string | null;
}

export interface SupplierRecord extends SupplierInput {
  id: string;
  is_active: boolean;
  created_at: string;
}

export interface ProductInput {
  allow_fractional: boolean;
  name: string;
  sku: string | null;
  category_id: string | null;
  supplier_id: string | null;
  unit: string;
  sale_price: string;
  cost_price: string;
  minimum_stock: number;
}

export interface ProductRecord extends ProductInput {
  id: string;
  category_name: string | null;
  supplier_name: string | null;
  stock: number;
  is_active: boolean;
  created_at: string;
}

export interface ProductPage {
  items: ProductRecord[];
  total: number;
  page: number;
  page_size: number;
}

export interface MovementRecord {
  unit_cost: string | null;
  source_type: string | null;
  source_id: string | null;
  user_id: string;
  id: string;
  branch_id: string;
  product_id: string;
  movement_type: string;
  quantity_delta: number;
  reason: string;
  created_at: string;
}

async function allPages<T>(
  token: string,
  path: string,
  state: string,
  search = "",
): Promise<T[]> {
  const records: T[] = [];
  for (let page = 1; ; page++) {
    const query = new URLSearchParams({
      page: String(page),
      page_size: "100",
      state,
    });
    if (search.trim()) query.set("search", search.trim());
    const batch = await apiRequest<T[]>(`${path}?${query}`, {
      accessToken: token,
    });
    records.push(...batch);
    if (batch.length < 100) return records;
  }
}
export const listCategories = (token: string, state = "active") =>
  allPages<CategoryRecord>(token, "/categories", state);

export const saveCategory = (token: string, name: string, id?: string) =>
  apiRequest<CategoryRecord>(id ? `/categories/${id}` : "/categories", {
    method: id ? "PUT" : "POST",
    accessToken: token,
    body: { name },
  });

export const deactivateCategory = (token: string, id: string) =>
  apiRequest<void>(`/categories/${id}`, {
    method: "DELETE",
    accessToken: token,
  });

export const listSuppliers = (
  token: string,
  search = "",
  page = 1,
  state = "active",
) =>
  apiRequest<SupplierRecord[]>(
    `/suppliers?${new URLSearchParams({ search, page: String(page), state, page_size: "20" })}`,
    { accessToken: token },
  );

export const saveSupplier = (
  token: string,
  input: SupplierInput,
  id?: string,
) =>
  apiRequest<SupplierRecord>(id ? `/suppliers/${id}` : "/suppliers", {
    method: id ? "PUT" : "POST",
    accessToken: token,
    body: input,
  });

export const deactivateSupplier = (token: string, id: string) =>
  apiRequest<void>(`/suppliers/${id}`, {
    method: "DELETE",
    accessToken: token,
  });

export const listProducts = (
  token: string,
  search = "",
  page = 1,
  page_size = 15,
  state = "active",
) =>
  apiRequest<ProductPage>(
    `/products?${new URLSearchParams({ search, page: String(page), page_size: String(page_size), state })}`,
    { accessToken: token },
  );

export const saveProduct = (token: string, input: ProductInput, id?: string) =>
  apiRequest<ProductRecord>(id ? `/products/${id}` : "/products", {
    method: id ? "PUT" : "POST",
    accessToken: token,
    body: input,
  });

export const deactivateProduct = (token: string, id: string) =>
  apiRequest<void>(`/products/${id}`, { method: "DELETE", accessToken: token });

export const createMovement = (
  token: string,
  productId: string,
  payload: {
    branch_id: string;
    movement_type: "entry" | "exit";
    quantity_delta: number;
    reason: string;
    unit_cost?: string | null;
  },
  idempotencyKey: string,
) =>
  apiRequest<MovementRecord>(`/products/${productId}/movements`, {
    method: "POST",
    accessToken: token,
    body: payload,
    headers: { "Idempotency-Key": idempotencyKey },
  });

export const listMovements = (token: string, productId: string) =>
  apiRequest<MovementRecord[]>(`/products/${productId}/movements`, {
    accessToken: token,
  });

export async function listSupplierOptions(
  token: string,
): Promise<SupplierRecord[]> {
  const records: SupplierRecord[] = [];
  for (let page = 1; ; page++) {
    const batch = await listSuppliers(token, "", page, "active");
    records.push(...batch);
    if (batch.length < 20) return records;
  }
}
