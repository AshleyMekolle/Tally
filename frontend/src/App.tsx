import { useEffect, useState } from "react";

import { Inbox } from "./Inbox";
import { Review } from "./Review";

/** The address after # decides the screen: "#/invoices/TAL_006" is a review. */
function readCaseId(): string | null {
  const match = window.location.hash.match(/^#\/invoices\/([\w-]+)$/);
  return match ? match[1] : null;
}

export function App() {
  const [caseId, setCaseId] = useState(readCaseId);

  useEffect(() => {
    function handleChange() {
      setCaseId(readCaseId());
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", handleChange);
    return () => window.removeEventListener("hashchange", handleChange);
  }, []);

  // "key" makes React start with a fresh screen for each invoice.
  return caseId ? <Review key={caseId} caseId={caseId} /> : <Inbox />;
}
