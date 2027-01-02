import type { InvoiceDetail, LineItem } from "./api";
import { formatDate, formatMoney, formatNumber } from "./format";

/** The papers to compare: invoice, purchase orders, deliveries, past invoices. */
export function Facts({ detail }: { detail: InvoiceDetail }) {
  const { invoice } = detail;

  return (
    <section className="facts">
      <h2>The facts</h2>

      <h3>Invoice, as Tally read it</h3>
      {invoice ? (
        <>
          <p>
            {formatDate(invoice.invoice_date)}. Purchase order:{" "}
            {invoice.po_number ?? "none on the invoice"}.
          </p>
          <PricedItems
            caption={`Invoice ${invoice.invoice_number}`}
            items={invoice.line_items}
            currency={invoice.currency}
          />
          <p className="printed-total">
            <span>Total printed on the invoice</span>
            <span className="amount">{formatMoney(invoice.total, invoice.currency)}</span>
          </p>
        </>
      ) : (
        <p>Not read yet.</p>
      )}

      <h3>Purchase orders</h3>
      {detail.purchase_orders.length === 0 && <p>None on file.</p>}
      {detail.purchase_orders.map((order) => (
        <div key={order.po_number}>
          <p>
            {order.po_number}, {order.supplier_name}
          </p>
          <PricedItems
            caption={`Purchase order ${order.po_number}`}
            items={order.line_items}
            currency={order.currency}
          />
        </div>
      ))}

      <h3>Deliveries</h3>
      {detail.deliveries.length === 0 && <p>None on file.</p>}
      {detail.deliveries.map((delivery, index) => (
        <div key={index}>
          <p>
            {delivery.po_number}, delivered {formatDate(delivery.delivery_date)}
          </p>
          <table>
            <caption>Delivery for {delivery.po_number}</caption>
            <thead>
              <tr>
                <th scope="col">Product</th>
                <th scope="col">Quantity</th>
              </tr>
            </thead>
            <tbody>
              {delivery.items.map((item, itemIndex) => (
                <tr key={itemIndex}>
                  <td>{item.description}</td>
                  <td>{formatNumber(item.quantity)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}

      <h3>Past invoices</h3>
      {detail.past_invoices.length === 0 && <p>None on file.</p>}
      {detail.past_invoices.map((past, index) => (
        <div key={index}>
          <p>
            {past.invoice_number}, {formatDate(past.invoice_date)},{" "}
            {past.po_number ?? "no purchase order"}
          </p>
          <PricedItems
            caption={`Past invoice ${past.invoice_number}`}
            items={past.line_items}
            currency={past.currency}
          />
        </div>
      ))}
    </section>
  );
}

function PricedItems(props: { caption: string; items: LineItem[]; currency: string }) {
  return (
    <table>
      <caption>{props.caption}</caption>
      <thead>
        <tr>
          <th scope="col">Product</th>
          <th scope="col">Qty</th>
          <th scope="col">Unit price</th>
          <th scope="col">Total ({props.currency})</th>
        </tr>
      </thead>
      <tbody>
        {props.items.map((item, index) => (
          <tr key={index}>
            <td>{item.description}</td>
            <td>{formatNumber(item.quantity)}</td>
            <td>{formatNumber(item.unit_price)}</td>
            <td>{formatNumber(item.line_total)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
