# Technical Specification: Procurement & Procure-to-Pay (P2P) (App 10)

## 1. Module Overview
The Procurement subsystem (`apps.procurement`) manages vendor suppliers, Request for Quotation (RFQ) competitive tenders, Purchase Orders (PO), Goods Receipt Notes (GRN), and 3-Way Match Vendor Bill verification.

---

## 2. Data Models & Entity Schemas

### 2.1. `Supplier`
- `supplier_code` (CharField, Unique): Vendor master ID (e.g. `VEND-1001`).
- `name`, `tax_identifier` (CharField).
- `rating_score` (DecimalField): Historical performance rating (0.00 to 5.00).
- `payment_terms_days` (IntegerField): Negotiated credit terms.

### 2.2. `PurchaseOrder` & `PurchaseOrderItem`
- `po_number` (CharField, Unique): PO identifier (e.g. `PO-2026-0001`).
- `warehouse` (ForeignKey): Destination receipt facility.
- `status`: `draft`, `issued`, `partially_received`, `received`, `cancelled`.
- `total_amount` (DecimalField).

### 2.3. `GoodsReceiptNote` (GRN) & `VendorBill`
- `grn_number` (CharField, Unique): Physical receipt confirmation.
- `is_three_way_matched` (BooleanField): Automated verification flag.

---

## 3. Business Logic & Invariants

### 3.1. 3-Way Matching Invariant
Before approving vendor bills for payment, the `ProcurementService` asserts:
$$\text{PO Quantity} = \text{GRN Received Quantity} = \text{Invoiced Quantity}$$
$$\text{PO Unit Cost} = \text{Invoiced Unit Cost}$$

### 3.2. Vendor OTIF (On-Time In-Full) Scorecard
$$\text{OTIF \%} = \frac{\text{Orders Delivered On-Time and In-Full}}{\text{Total Purchase Orders}} \times 100$$
Evaluates supplier quality grades (A, B, C, D) based on historical delivery logs.
