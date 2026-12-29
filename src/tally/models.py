from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class ExceptionType(StrEnum):
    QUANTITY_MISMATCH = "quantity_mismatch"
    UNIT_PRICE_MISMATCH = "unit_price_mismatch"
    TOTAL_CALCULATION_MISMATCH = "total_calculation_mismatch"
    DUPLICATE_INVOICE = "duplicate_invoice"
    MISSING_PO_REFERENCE = "missing_po_reference"


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier_name: str
    invoice_number: str
    invoice_date: date
    po_number: str | None
    currency: str
    line_items: list[LineItem]
    total: Decimal


class ExpectedException(BaseModel):
    type: ExceptionType
    amount_at_risk: Decimal | None = None


class DeliveredItem(BaseModel):
    description: str
    quantity: int


class PurchaseOrder(BaseModel):
    supplier_name: str
    po_number: str
    currency: str
    line_items: list[LineItem]


class Delivery(BaseModel):
    po_number: str
    delivery_date: date
    items: list[DeliveredItem]


class Case(BaseModel):
    case_id: str
    language: str
    layout: str = "table"
    invoice: Invoice
    expected_exceptions: list[ExpectedException]
    past_invoices: list[Invoice] = []
    purchase_orders: list[PurchaseOrder] = []
    deliveries: list[Delivery] = []
