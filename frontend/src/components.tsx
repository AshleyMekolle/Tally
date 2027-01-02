// Small pieces used by both screens.

import { useLayoutEffect, useRef, type ReactNode } from "react";

import type { Problem, Status } from "./api";
import { formatMoney, problemLabel, STATUS_LABELS } from "./format";

const STATUS_ICONS: Record<Status, string> = {
  not_started: "M6 12h12",
  running: "M12 5v7l5 3",
  waiting: "M9 6v12M15 6v12",
  clean: "M5 12l5 5 9-10",
  approved: "M5 12l5 5 9-10",
  rejected: "M6 6l12 12M18 6L6 18",
  failed: "M12 5v9M12 18v1",
};

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span className={`status status-${status}`}>
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d={STATUS_ICONS[status]} />
      </svg>
      {STATUS_LABELS[status]}
    </span>
  );
}

export function Star() {
  return (
    <svg className="star" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 0c1 8 4 11 12 12-8 1-11 4-12 12-1-8-4-11-12-12 8-1 11-4 12-12z" />
    </svg>
  );
}

export function ProblemList(props: { problems: Problem[]; currency: string | null }) {
  return (
    <ul className="problems">
      {props.problems.map((problem) => (
        <li key={problem.type}>
          <span>{problemLabel(problem.type)}</span>
          <span className="amount">
            {problem.amount_at_risk === null
              ? "No amount"
              : formatMoney(problem.amount_at_risk, props.currency)}
          </span>
        </li>
      ))}
    </ul>
  );
}

/** role="alert" makes screen readers read the error as soon as it appears. */
export function ErrorMessage(props: { message: string; onRetry?: () => void }) {
  return (
    <div className="error" role="alert">
      <p>{props.message}</p>
      {props.onRetry && (
        <button className="button" onClick={props.onRetry}>
          Reload
        </button>
      )}
    </div>
  );
}

/** The browser's own <dialog> handles the Escape key and keeps focus inside. */
export function ConfirmDialog(props: {
  title: string;
  confirmLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
  children: ReactNode;
}) {
  const dialog = useRef<HTMLDialogElement>(null);

  // A layout effect closes the dialog before React removes it, so the browser can
  // move the keyboard focus back to the button that opened it.
  useLayoutEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => element?.close();
  }, []);

  return (
    <dialog ref={dialog} aria-labelledby="dialog-title" onCancel={props.onCancel}>
      <h2 id="dialog-title">{props.title}</h2>
      <p>{props.children}</p>
      <div className="actions">
        <button className="button" onClick={props.onCancel}>
          Cancel
        </button>
        <button className="button button-dark" onClick={props.onConfirm}>
          {props.confirmLabel}
        </button>
      </div>
    </dialog>
  );
}
