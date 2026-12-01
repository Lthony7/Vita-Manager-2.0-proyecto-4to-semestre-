import { apiRequest } from "./apiClient";
import type { ProductRecord, SupplierRecord } from "./catalogService";

export interface SaleLineInput {
  product_id: string;
  quantity: number;
}

export interface SaleInput {
  branch_id: string;
  client_id: string;
  lines: SaleLineInput[];
  notes: string | null;
  due_date?: string | null;
}

export interface SaleLineRecord extends SaleLineInput {
  id: string;
  product_name: string;
  unit_price: string;
  line_total: string;
}

export interface SaleRecord {
  id: string;
  code: string;
  branch_id: string;
  client_id: string;
  client_name: string;
  user_id: string;
  subtotal: string;
  tax_total: string;
  total: string;
  amount_paid: string;
  balance_due: string;
  net_total: string;
  returned_amount: string;
  refunded_amount: string;
  credit_balance: string;
  status: "pending" | "paid" | "void";
  notes: string | null;
  due_date?: string | null;
  created_at: string;
  lines?: SaleLineRecord[];
}

export interface SalePaymentRecord {
  id: string;
  invoice_id: string;
  amount: string;
  method: string;
  created_at: string;
}

export interface CashSessionRecord {
  closing_note: string | null;
  id: string;
  branch_id: string;
  opening_cash: string;
  expected_cash: string | null;
  counted_cash: string | null;
  difference: string | null;
  status: "open" | "closed";
  opened_at: string;
  closed_at: string | null;
}

export interface CashMovementRecord {
  source_type: string | null;
  source_id: string | null;
  reversal_of_id: string | null;
  id: string;
  session_id: string;
  movement_type: "income" | "expense";
  amount: string;
  method: string;
  affects_cash: boolean;
  description: string;
  created_at: string;
}

export interface PurchaseRecord {
  id: string;
  code: string;
  branch_id: string;
  supplier_id: string;
  supplier_name: string;
  user_id: string;
  subtotal: string;
  total: string;
  amount_paid: string;
  balance_due: string;
  net_total: string;
  returned_amount: string;
  refunded_amount: string;
  credit_balance: string;
  status: "pending" | "paid" | "void";
  notes: string | null;
  due_date?: string | null;
  created_at: string;
  lines?: Array<{
    id: string;
    product_id: string;
    product_name: string;
    quantity: number;
    unit_cost: string;
    line_total: string;
  }>;
}

export interface ExpenseRecord {
  status: "posted" | "void";
  id: string;
  branch_id: string;
  session_id: string;
  category: string;
  description: string;
  amount: string;
  payment_method: "cash" | "card" | "transfer" | "other";
  receipt_reference: string | null;
  created_at: string;
}

export const listExpenses = (
  token: string,
  query = new URLSearchParams(),
): Promise<ExpenseRecord[]> =>
  apiRequest(`/expenses?${query}`, { accessToken: token });

export function createExpense(
  token: string,
  payload: {
    branch_id: string;
    category: string;
    description: string;
    amount: string;
    payment_method: ExpenseRecord["payment_method"];
    receipt_reference: string | null;
  },
  idempotencyKey: string,
): Promise<ExpenseRecord> {
  return apiRequest("/expenses", {
    method: "POST",
    accessToken: token,
    headers: { "Idempotency-Key": idempotencyKey },
    body: payload,
  });
}

export function listPurchases(
  token: string,
  query = new URLSearchParams(),
): Promise<PurchaseRecord[]> {
  return apiRequest(`/purchases?${query}`, { accessToken: token });
}

export function createPurchase(
  token: string,
  payload: {
    branch_id: string;
    supplier_id: string;
    lines: Array<{ product_id: string; quantity: number; unit_cost: string }>;
    notes: string | null;
    due_date?: string | null;
  },
  idempotencyKey: string,
): Promise<PurchaseRecord> {
  return apiRequest("/purchases", {
    method: "POST",
    accessToken: token,
    headers: { "Idempotency-Key": idempotencyKey },
    body: payload,
  });
}

export function createPurchasePayment(
  token: string,
  purchaseId: string,
  payload: { amount: string; method: "cash" | "card" | "transfer" | "other" },
  idempotencyKey: string,
): Promise<SalePaymentRecord> {
  return apiRequest(`/purchases/${purchaseId}/payments`, {
    method: "POST",
    accessToken: token,
    headers: { "Idempotency-Key": idempotencyKey },
    body: payload,
  });
}

export function listSales(
  token: string,
  query = new URLSearchParams(),
): Promise<SaleRecord[]> {
  return apiRequest(`/sales?${query}`, { accessToken: token });
}

export function getSale(token: string, saleId: string): Promise<SaleRecord> {
  return apiRequest(`/sales/${saleId}`, { accessToken: token });
}

export function createSale(
  token: string,
  payload: SaleInput,
  idempotencyKey: string,
): Promise<SaleRecord> {
  return apiRequest("/sales", {
    method: "POST",
    accessToken: token,
    headers: { "Idempotency-Key": idempotencyKey },
    body: payload,
  });
}

export function createSalePayment(
  token: string,
  saleId: string,
  payload: { amount: string; method: "cash" | "card" | "transfer" | "other" },
  idempotencyKey: string,
): Promise<SalePaymentRecord> {
  return apiRequest(`/sales/${saleId}/payments`, {
    method: "POST",
    accessToken: token,
    headers: { "Idempotency-Key": idempotencyKey },
    body: payload,
  });
}

export function currentCashSession(
  token: string,
  branchId: string,
): Promise<CashSessionRecord | null> {
  const query = new URLSearchParams({ branch_id: branchId });
  return apiRequest(`/cash-sessions/current?${query}`, { accessToken: token });
}

export function openCashSession(
  token: string,
  branchId: string,
  openingCash: string,
): Promise<CashSessionRecord> {
  return apiRequest("/cash-sessions", {
    method: "POST",
    accessToken: token,
    body: { branch_id: branchId, opening_cash: openingCash },
  });
}

export function listCashMovements(
  token: string,
  sessionId: string,
): Promise<CashMovementRecord[]> {
  return apiRequest(`/cash-sessions/${sessionId}/movements`, {
    accessToken: token,
  });
}

export function addCashMovement(
  token: string,
  sessionId: string,
  payload: {
    movement_type: "income" | "expense";
    amount: string;
    description: string;
  },
  idempotencyKey: string,
): Promise<CashMovementRecord> {
  return apiRequest(`/cash-sessions/${sessionId}/movements`, {
    method: "POST",
    accessToken: token,
    headers: { "Idempotency-Key": idempotencyKey },
    body: payload,
  });
}

export function closeCashSession(
  token: string,
  sessionId: string,
  countedCash: string,
  closingNote = "",
): Promise<CashSessionRecord> {
  return apiRequest(`/cash-sessions/${sessionId}/close`, {
    method: "POST",
    accessToken: token,
    body: { counted_cash: countedCash, closing_note: closingNote || null },
  });
}
