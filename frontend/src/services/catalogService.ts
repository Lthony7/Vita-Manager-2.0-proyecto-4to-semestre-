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

export interface MovementRecord {
  id: string;
  branch_id: string;
  product_id: string;
  movement_type: string;
  quantity_delta: number;
  reason: string;
  created_at: string;
}

export const listCategories = (token: string) =>
  apiRequest<CategoryRecord[]>("/categories", { accessToken: token });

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

export const listSuppliers = (token: string) =>
  apiRequest<SupplierRecord[]>("/suppliers", { accessToken: token });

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

export const listProducts = (token: string, search = "") => {
  const query = new URLSearchParams();
  if (search.trim()) query.set("search", search.trim());
  return apiRequest<ProductRecord[]>(`/products?${query}`, {
    accessToken: token,
  });
};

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
  },
) =>
  apiRequest<MovementRecord>(`/products/${productId}/movements`, {
    method: "POST",
    accessToken: token,
    body: payload,
  });

export const listMovements = (token: string, productId: string) =>
  apiRequest<MovementRecord[]>(`/products/${productId}/movements`, {
    accessToken: token,
  });
