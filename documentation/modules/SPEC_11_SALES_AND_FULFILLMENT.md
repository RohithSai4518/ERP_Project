# Technical Specification: Sales Order Fulfillment & Order-to-Cash (O2C) (App 11)

## 1. Module Overview
The Sales subsystem (`apps.sales`) manages commercial quotations, sales orders, warehouse dispatch fulfillment, tax invoicing, customer payments, recurring SaaS subscription billing, and sales representative commission calculation.

---

## 2. Data Models & Entity Schemas

### 2.1. `SalesQuotation` & `SalesOrder`
- `so_number` (CharField, Unique): Order identifier (e.g. `SO-2026-0001`).
- `customer` (ForeignKey): Billed enterprise customer.
- `subtotal`, `tax_amount`, `discount_amount`, `total_amount` (DecimalField).
- `status`: `draft`, `confirmed`, `processing`, `shipped`, `delivered`, `invoiced`, `cancelled`.

### 2.2. `CustomerInvoice` & `PaymentReceipt`
- `invoice_number` (CharField, Unique): Tax invoice code (e.g. `INV-2026-0001`).
- `due_date` (DateField): Net 30/45/60 payment deadline.
- `paid_amount`, `balance_due` (DecimalField).
- `status`: `draft`, `sent`, `paid`, `partially_paid`, `overdue`, `void`.

---

## 3. Business Logic & Invariants

### 3.1. Atomic Fulfillment & COGS Recognition
When `SalesOrderFulfillmentService.fulfill_sales_order()` is executed within an atomic database transaction:
1. Validates stock availability across ordered line items.
2. Deducts units from `StockLevel.quantity_on_hand`.
3. Consumes FIFO valuation layers from `StockValuationLayer`, calculating exact Cost of Goods Sold.
4. Generates immutable General Ledger postings:
   - Debit: Cost of Goods Sold (`5010`).
   - Credit: Merchandise Inventory (`1200`).

### 3.2. Sales Rep Commission Tier Accelerator
- Base quota attainment: 5% on gross revenue.
- Accelerator: 7.5% on incremental revenue exceeding 100% quota attainment.
