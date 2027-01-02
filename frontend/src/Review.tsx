import { useCallback, useEffect, useRef, useState } from "react";

import {
  decideInvoice,
  getInvoice,
  getPdfUrl,
  type Decision,
  type InvoiceDetail,
  type Status,
} from "./api";
import { ConfirmDialog, ErrorMessage, ProblemList, StatusBadge } from "./components";
import { Facts } from "./Facts";
import { formatMoney } from "./format";

const STATUS_MESSAGES: Record<Status, string> = {
  not_started: "Tally has not read this invoice yet. Start the check from the inbox.",
  running: "Tally is checking this invoice. This page updates by itself.",
  waiting: "Compare the facts with the PDF, then approve or reject.",
  clean: "The Python checks found no problems, so no decision is needed.",
  approved: "You approved this invoice.",
  rejected: "You rejected this invoice. The email draft is below.",
  failed: "The last check did not finish. You can try again from the inbox.",
};

export function Review({ caseId }: { caseId: string }) {
  const [detail, setDetail] = useState<InvoiceDetail | null>(null);
  const [loadError, setLoadError] = useState("");
  const [saveError, setSaveError] = useState("");
  const [asking, setAsking] = useState<Decision | null>(null);
  const [saving, setSaving] = useState(false);
  const statusArea = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    try {
      setDetail(await getInvoice(caseId));
      setLoadError("");
    } catch (error) {
      setLoadError((error as Error).message);
    }
  }, [caseId]);

  useEffect(() => {
    load();
  }, [load]);

  const isRunning = detail?.status === "running";
  useEffect(() => {
    if (!isRunning) return;
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [isRunning, load]);

  async function save(decision: Decision) {
    setAsking(null); // This closes the dialog, so a second click is impossible.
    setSaving(true);
    setSaveError("");
    try {
      setDetail(await decideInvoice(caseId, decision));
      statusArea.current?.focus(); // Take the user to the result.
    } catch (error) {
      setSaveError((error as Error).message);
      await load();
    }
    setSaving(false);
  }

  const invoice = detail?.invoice;
  const name = invoice?.invoice_number ?? caseId;

  return (
    <main className="page">
      <a className="label back" href="#/">
        <span aria-hidden="true">&#8592;</span> Back to inbox
      </a>

      {loadError && <ErrorMessage message={loadError} onRetry={load} />}
      {!detail && !loadError && <p role="status">Loading invoice…</p>}

      {detail && (
        <>
          <header className="review-header">
            <div>
              <p className="label">{invoice ? `${name} / ${caseId}` : "Invoice"}</p>
              <h1>{invoice?.supplier_name ?? caseId}</h1>
            </div>
            {invoice && (
              <p className="review-total">
                <span className="label">Invoice total</span>
                <span className="amount">
                  {formatMoney(invoice.total, invoice.currency)}
                </span>
              </p>
            )}
          </header>

          <div className="status-area" ref={statusArea} tabIndex={-1} aria-live="polite">
            <StatusBadge status={detail.status} />
            <p>{STATUS_MESSAGES[detail.status]}</p>
          </div>

          <div className="review-grid">
            <section className="pdf" aria-label="Invoice PDF">
              {/* The part after # hides the thumbnails and fits the page width. */}
              <iframe
                src={`${getPdfUrl(caseId)}#navpanes=0&view=FitH`}
                title={`PDF of invoice ${name}`}
              />
              <a className="button" href={getPdfUrl(caseId)} target="_blank" rel="noreferrer">
                Open PDF in a new tab <span aria-hidden="true">&#8599;</span>
              </a>
            </section>

            <div className="review-side">
              {detail.email && <EmailDraft email={detail.email} />}

              {detail.problems.length > 0 && (
                <section className="card">
                  <h2>Problems</h2>
                  <p className="label row-labels">
                    <span>Found by Python</span>
                    <span>Amount at risk</span>
                  </p>
                  <ProblemList
                    problems={detail.problems}
                    currency={invoice?.currency ?? null}
                  />
                </section>
              )}

              {detail.warnings.length > 0 && (
                <section className="card">
                  <h2>Warnings</h2>
                  <p className="label">Check these by hand</p>
                  <ul className="warnings">
                    {detail.warnings.map((warning) => (
                      <li key={warning}>{warning}</li>
                    ))}
                  </ul>
                </section>
              )}

              {detail.explanation && (
                <section className="ai">
                  <h2 className="label">AI explanation, please verify</h2>
                  <p>{detail.explanation}</p>
                </section>
              )}

              <Facts detail={detail} />

              {saveError && <ErrorMessage message={saveError} />}

              {detail.status === "waiting" && (
                <section className="decision" aria-label="Your decision">
                  <h2>Your decision</h2>
                  <div className="actions">
                    <button
                      className="button button-dark"
                      disabled={saving}
                      onClick={() => setAsking("approve")}
                    >
                      Approve
                    </button>
                    <button
                      className="button"
                      disabled={saving}
                      onClick={() => setAsking("reject")}
                    >
                      Reject
                    </button>
                    {saving && <p role="status">Saving…</p>}
                  </div>
                </section>
              )}
            </div>
          </div>
        </>
      )}

      {asking && (
        <ConfirmDialog
          title={asking === "approve" ? `Approve ${name}?` : `Reject ${name}?`}
          confirmLabel={asking === "approve" ? "Yes, approve" : "Yes, reject"}
          onConfirm={() => save(asking)}
          onCancel={() => setAsking(null)}
        >
          {asking === "reject" &&
            "Tally will write an email draft for the supplier. It will not be sent. "}
          You can't change this decision later.
        </ConfirmDialog>
      )}
    </main>
  );
}

function EmailDraft({ email }: { email: string }) {
  const [message, setMessage] = useState("");

  async function copy() {
    try {
      await navigator.clipboard.writeText(email);
      setMessage("Copied");
    } catch {
      setMessage("Copy did not work. Select the text and copy it yourself.");
    }
  }

  return (
    <section className="card">
      <div className="email-header">
        <h2>Email draft</h2>
        <span className="not-sent">Not sent</span>
      </div>
      <p className="email">{email}</p>
      <div className="actions">
        <button className="button button-dark" onClick={copy}>
          Copy
        </button>
        <span role="status">{message}</span>
      </div>
    </section>
  );
}
