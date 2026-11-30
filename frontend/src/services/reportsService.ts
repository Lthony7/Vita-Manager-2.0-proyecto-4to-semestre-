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

export const getDashboardSummary = (token: string) =>
  apiRequest<DashboardSummary>("/dashboard/summary", { accessToken: token });
