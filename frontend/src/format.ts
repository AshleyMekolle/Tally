// Small helpers that turn backend values into text for people.

import type { Status } from "./api";

export const STATUS_LABELS: Record<Status, string> = {
  not_started: "Not checked",
  running: "Checking",
  waiting: "Waiting for you",
  clean: "No problems",
  approved: "Approved",
  rejected: "Rejected",
  failed: "Check failed",
};

const PROBLEM_LABELS: Record<string, string> = {
  quantity_mismatch: "Billed for more than was delivered",
  unit_price_mismatch: "Unit price is above the agreed price",
  total_calculation_mismatch: "Total does not match the line items",
  duplicate_invoice: "Invoice was already received",
  missing_po_reference: "No valid purchase order number",
};

export function problemLabel(type: string): string {
  return PROBLEM_LABELS[type] ?? type;
}

export function formatNumber(value: string | number): string {
  return Number(value).toLocaleString("en-US", { maximumFractionDigits: 2 });
}

export function formatMoney(value: string, currency: string | null): string {
  return `${currency ?? ""} ${formatNumber(value)}`.trim();
}

export function formatDate(value: string): string {
  // UTC stops the date moving by a day in other time zones.
  return new Date(value).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}
