import { apiRequest } from "./apiClient";

export interface DashboardSummary {
  today_sales: string;
  month_sales: string;
  receivables: string;
  payables: string;
  active_products: number;
  low_stock_products: number;
  active_clients: number;
}

export interface DashboardTrendPoint {
  date: string;
  sales: string;
  gross_margin: string | null;
}

export interface DashboardStockAlert {
  product_id: string;
  product_name: string;
  sku: string | null;
  unit: string;
  branch_id: string;
  branch_name: string;
  quantity: string;
  minimum: string;
  status: "low" | "out";
  supplier_id: string | null;
  supplier_name: string | null;
}

export interface DashboardOverview {
  period_days: 7 | 30;
  branch_id: string | null;
  branches: { id: string; name: string }[];
  sales_total: string;
  gross_margin_total: string | null;
  series: DashboardTrendPoint[];
  stock_counts: { available: number; low: number; out: number };
  stock_alerts: DashboardStockAlert[];
}

export const getDashboardSummary = (token: string, branchId = "") => {
  const query = branchId ? `?branch_id=${encodeURIComponent(branchId)}` : "";
  return apiRequest<DashboardSummary>(`/dashboard/summary${query}`, {
    accessToken: token,
  });
};

export const getDashboardOverview = (
  token: string,
  days: 7 | 30,
  branchId = "",
) => {
  const query = new URLSearchParams({ days: String(days) });
  if (branchId) query.set("branch_id", branchId);
  return apiRequest<DashboardOverview>(`/dashboard/overview?${query}`, {
    accessToken: token,
  });
};
