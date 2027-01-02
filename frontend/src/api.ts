// Every call to the backend is in this file.
// Amounts are text ("1000000"), because Python sends exact decimals as text.

export type Status =
  | "not_started"
  | "running"
  | "waiting"
  | "clean"
  | "approved"
  | "rejected"
  | "failed";

export type Problem = { type: string; amount_at_risk: string | null };

export type LineItem = {
  description: string;
  quantity: number;
  unit_price: string;
  line_total: string;
};

export type Invoice = {
  supplier_name: string;
  invoice_number: string;
  invoice_date: string;
  po_number: string | null;
  currency: string;
  line_items: LineItem[];
  total: string;
};

export type PurchaseOrder = {
  supplier_name: string;
  po_number: string;
  currency: string;
  line_items: LineItem[];
};

export type Delivery = {
  po_number: string;
  delivery_date: string;
  items: { description: string; quantity: number }[];
};

export type InvoiceSummary = {
  case_id: string;
  status: Status;
  supplier_name: string | null;
  invoice_number: string | null;
  total: string | null;
  currency: string | null;
  problems: Problem[];
  warnings: string[];
};

export type InvoiceDetail = {
  case_id: string;
  status: Status;
  invoice: Invoice | null;
  problems: Problem[];
  warnings: string[];
  explanation: string;
  purchase_orders: PurchaseOrder[];
  deliveries: Delivery[];
  past_invoices: Invoice[];
  decision: string;
  email: string;
};

export type Decision = "approve" | "reject";

const NO_SERVER = "Can't reach the Tally server. Check that the backend is running.";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  let data: unknown;
  try {
    response = await fetch(`/api/invoices${path}`, options);
    data = await response.json();
  } catch {
    throw new Error(NO_SERVER);
  }

  if (!response.ok) {
    // FastAPI puts its friendly message in "detail".
    const detail = (data as { detail?: unknown }).detail;
    throw new Error(typeof detail === "string" ? detail : "Something went wrong.");
  }
  return data as T;
}

export function getInvoices() {
  return request<InvoiceSummary[]>("");
}

export function getInvoice(caseId: string) {
  return request<InvoiceDetail>(`/${caseId}`);
}

export function startInvoice(caseId: string) {
  return request<InvoiceDetail>(`/${caseId}/start`, { method: "POST" });
}

export function decideInvoice(caseId: string, decision: Decision) {
  return request<InvoiceDetail>(`/${caseId}/decision`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision }),
  });
}

export function getPdfUrl(caseId: string) {
  return `/api/invoices/${caseId}/pdf`;
}
