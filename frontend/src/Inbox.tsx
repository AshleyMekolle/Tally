import { useCallback, useEffect, useRef, useState } from "react";

import { getInvoices, startInvoice, type InvoiceSummary, type Status } from "./api";
import { ErrorMessage, ProblemList, Star, StatusBadge } from "./components";
import { formatMoney, STATUS_LABELS } from "./format";

type Filter = Status | "all";

const FILTERS: Filter[] = [
  "all",
  "waiting",
  "not_started",
  "running",
  "failed",
  "clean",
  "approved",
  "rejected",
];

export function Inbox() {
  const [invoices, setInvoices] = useState<InvoiceSummary[] | null>(null);
  const [loadError, setLoadError] = useState("");
  const [checkError, setCheckError] = useState("");
  const [filter, setFilter] = useState<Filter>("all");
  const [checkingId, setCheckingId] = useState<string | null>(null);
  // State updates a moment after a click. A ref updates at once, so it also
  // stops a very fast second click.
  const isChecking = useRef(false);

  const load = useCallback(async () => {
    try {
      setInvoices(await getInvoices());
      setLoadError("");
    } catch (error) {
      setLoadError((error as Error).message);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // If a check is running (maybe in another tab), look again every 3 seconds.
  const someRunning = invoices?.some((invoice) => invoice.status === "running");
  useEffect(() => {
    if (!someRunning) return;
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [someRunning, load]);

  async function check(caseId: string) {
    if (isChecking.current) return;
    isChecking.current = true;
    setCheckingId(caseId);
    setCheckError("");
    try {
      await startInvoice(caseId);
    } catch (error) {
      setCheckError(`${caseId}: ${(error as Error).message}`);
    }
    await load();
    setCheckingId(null);
    isChecking.current = false;
  }

  // Show "Checking" at once, without waiting for the next load.
  const rows = (invoices ?? []).map((invoice) =>
    invoice.case_id === checkingId
      ? { ...invoice, status: "running" as Status }
      : invoice,
  );
  const count = (name: Filter) =>
    name === "all" ? rows.length : rows.filter((row) => row.status === name).length;
  const visible = rows.filter((row) => filter === "all" || row.status === filter);

  return (
    <main className="page">
      <header className="hero">
        <p className="label brand">
          Tally <span className="line" /> Invoice checks <Star />
        </p>
        <h1>
          Invoice
          <br />
          inbox
        </h1>
        {invoices && (
          <p className="waiting">
            <span className="huge">{count("waiting")}</span>
            <span className="label">
              <span aria-hidden="true">&#8594;</span> waiting for your decision
            </span>
          </p>
        )}
      </header>

      {loadError && <ErrorMessage message={loadError} onRetry={load} />}
      {checkError && <ErrorMessage message={checkError} />}
      {!invoices && !loadError && <p role="status">Loading invoices…</p>}

      {invoices && (
        <>
          <div className="filters" role="group" aria-label="Filter by status">
            {FILTERS.map((name) => (
              <button
                key={name}
                className="filter"
                aria-pressed={filter === name}
                onClick={() => setFilter(name)}
              >
                {name === "all" ? "All" : STATUS_LABELS[name]} ({count(name)})
              </button>
            ))}
          </div>

          <p className="hint">Checks use AI, so there is a daily limit. Only this browser can see your
            progress.</p>

          {visible.length === 0 && (
            <p className="empty">
              {rows.length === 0
                ? "There are no invoices in the inbox."
                : "No invoices have this status."}
            </p>
          )}

          <ul className="invoices">
            {visible.map((invoice) => (
              <InvoiceRow
                key={invoice.case_id}
                invoice={invoice}
                disabled={checkingId !== null}
                onCheck={() => check(invoice.case_id)}
              />
            ))}
          </ul>
        </>
      )}
    </main>
  );
}

function InvoiceRow(props: {
  invoice: InvoiceSummary;
  disabled: boolean;
  onCheck: () => void;
}) {
  const { invoice } = props;
  const { case_id, status, problems, warnings } = invoice;
  const canCheck = status === "not_started" || status === "failed";

  return (
    <li className="card invoice-row" aria-busy={status === "running"}>
      <StatusBadge status={status} />

      <div>
        <h2>{invoice.supplier_name ?? case_id}</h2>
        <p className="label">
          {invoice.invoice_number
            ? `${invoice.invoice_number} / ${case_id}`
            : "Supplier not read yet"}
        </p>
      </div>

      <div>
        <p className="label row-labels">
          <span>Problem</span>
          {problems.length > 0 && <span>Amount at risk</span>}
        </p>
        <ProblemList problems={problems} currency={invoice.currency} />
        {warnings.length > 0 && <p>Products to check by hand: {warnings.length}</p>}
        {problems.length === 0 && warnings.length === 0 && (
          <p>{invoice.total ? "None found" : "Not known yet"}</p>
        )}
      </div>

      <div className="row-total">
        <p className="label">Invoice total</p>
        <p className="amount">
          {invoice.total ? formatMoney(invoice.total, invoice.currency) : "Not known yet"}
        </p>
      </div>

      <div className="actions">
        {canCheck && (
          <button
            className="button button-purple"
            disabled={props.disabled}
            onClick={props.onCheck}
            aria-label={`${status === "failed" ? "Try again" : "Check invoice"} ${case_id}`}
          >
            {status === "failed" ? "Try again" : "Check invoice"}
          </button>
        )}
        {status === "running" && <p role="status">Checking, please wait…</p>}
        <a
          className={status === "waiting" ? "button button-dark" : "button"}
          href={`#/invoices/${case_id}`}
          aria-label={`${status === "waiting" ? "Review" : "Open"} ${case_id}`}
        >
          {status === "waiting" ? "Review" : "Open"} <span aria-hidden="true">&#8594;</span>
        </a>
      </div>
    </li>
  );
}
