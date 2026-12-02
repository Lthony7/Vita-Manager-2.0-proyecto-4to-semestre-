import { apiRequest } from "./apiClient";

export const FEATURE_OPTIONS = [
  { value: "clients", label: "Clientes y proveedores" },
  { value: "catalog", label: "Catálogo de productos" },
  { value: "inventory", label: "Inventario y kardex" },
  { value: "sales", label: "Ventas, facturas y devoluciones" },
  { value: "purchases", label: "Compras y cuentas por pagar" },
  { value: "cash", label: "Caja y movimientos" },
  { value: "expenses", label: "Gastos" },
  { value: "reports", label: "Reportes comerciales" },
] as const;

export type SubscriptionStatus =
  | "unsubscribed"
  | "active"
  | "trial"
  | "past_due"
  | "canceled"
  | "expired";

export interface PlanVersion {
  id: string;
  version: number;
  price_monthly: string;
  billing_months: number;
  max_users: number | null;
  max_branches: number | null;
  max_products: number | null;
  features: string[];
  is_available: boolean;
  created_at: string;
}

export interface PlanVersionOption extends PlanVersion {
  plan_id: string;
  plan_code: string;
  plan_name: string;
}

export interface PlatformPlan {
  id: string;
  code: string;
  name: string;
  description: string | null;
  status: "active" | "inactive";
  created_at: string;
  versions_count: number;
  latest_version: PlanVersion | null;
}

export interface PlatformPlanDetail extends PlatformPlan {
  versions: PlanVersion[];
}

export interface SubscriptionLimit {
  key: "users" | "branches" | "products";
  label: string;
  limit: number | null;
  used: number;
  remaining: number | null;
}

export interface SubscriptionFeature {
  code: string;
  name: string;
  enabled: boolean;
}

export interface SubscriptionPeriod {
  id: string;
  starts_on: string;
  ends_on: string;
  amount: string;
  currency: string;
  status: "current" | "closed" | "canceled";
}

export interface SubscriptionSummary {
  company_id: string;
  company_name: string | null;
  effective_status: SubscriptionStatus;
  allowed: boolean;
  plan: {
    id: string;
    code: string;
    name: string;
    description: string | null;
    status: "active" | "inactive";
    version: PlanVersion;
  } | null;
  subscription: {
    id: string;
    status: string;
    starts_on: string;
    ends_on: string;
    auto_renew: boolean;
    cancel_at_period_end: boolean;
    canceled_at: string | null;
  } | null;
  limits: SubscriptionLimit[];
  usage: { users: number; branches: number; products: number };
  features: SubscriptionFeature[];
  periods: SubscriptionPeriod[];
}

export interface PlatformSubscriptionRow {
  id: string;
  company_id: string;
  company_name: string;
  plan_code: string;
  plan_name: string;
  plan_version: number;
  status: SubscriptionStatus;
  starts_on: string;
  ends_on: string;
  auto_renew: boolean;
  cancel_at_period_end: boolean;
  price_monthly: string;
}

export function getSubscription(
  accessToken: string,
): Promise<SubscriptionSummary> {
  return apiRequest("/subscription", { accessToken });
}
