from decimal import Decimal

from tally.models import Case

TEXT = {
    "en": {
        "subject": "Subject: Question about invoice {number}",
        "hello": "Hello {supplier},",
        "intro": "Thank you for invoice {number}. We can't process it yet because:",
        "ask": "Could you please check this and send a corrected invoice or credit note?",
        "bye": "Kind regards,\nFinance team",
        "quantity_mismatch": "The quantity billed is more than we received",
        "unit_price_mismatch": "The unit price is higher than the agreed price",
        "total_calculation_mismatch": "The total does not match the line items",
        "duplicate_invoice": "We have already received this invoice",
        "missing_po_reference": "We could not find a valid purchase order number",
        "other": "Some products do not match our purchase order",
    },
    "fr": {
        "subject": "Objet : Question sur la facture {number}",
        "hello": "Bonjour {supplier},",
        "intro": "Merci pour la facture {number}. Nous ne pouvons pas encore la traiter :",
        "ask": "Pourriez-vous vérifier et nous envoyer une facture corrigée ou un avoir ?",
        "bye": "Cordialement,\nLe service financier",
        "quantity_mismatch": "La quantité facturée dépasse la quantité reçue",
        "unit_price_mismatch": "Le prix unitaire est supérieur au prix convenu",
        "total_calculation_mismatch": "Le total ne correspond pas aux lignes",
        "duplicate_invoice": "Nous avons déjà reçu cette facture",
        "missing_po_reference": "Aucun numéro de bon de commande valide trouvé",
        "other": "Certains produits ne correspondent pas au bon de commande",
    },
}


def draft_email(case: Case, problems: list[dict]) -> str:
    """Write a supplier email. It is only a draft and is never sent."""
    text = TEXT["fr" if case.language == "fr" else "en"]
    invoice = case.invoice
    reasons = []

    for problem in problems:
        reason = f"- {text[problem['type']]}"
        if problem["amount_at_risk"] is not None:
            amount = abs(Decimal(problem["amount_at_risk"]))
            reason += f" ({invoice.currency} {amount:,.0f})"
        reasons.append(reason)

    if not reasons:
        reasons.append(f"- {text['other']}")

    return "\n\n".join(
        [
            text["subject"].format(number=invoice.invoice_number),
            text["hello"].format(supplier=invoice.supplier_name),
            text["intro"].format(number=invoice.invoice_number),
            "\n".join(reasons),
            text["ask"],
            text["bye"],
        ]
    )