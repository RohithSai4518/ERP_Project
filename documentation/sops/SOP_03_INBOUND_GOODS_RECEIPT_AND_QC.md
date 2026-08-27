# Standard Operating Procedure (SOP-03): Inbound Goods Receipt & Quality Control

## 1. Purpose & Scope
This SOP defines the procedures for warehouse receiving dock operations, physical cargo inspection, batch/lot barcode tagging, Goods Receipt Note (GRN) posting, and FIFO stock valuation layer initialization.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Freight Dock Arrival & Unloading
1. Inspect carrier bill of lading (BOL) and vendor packing slip.
2. Check physical pallets and cartons for transit damage or seal tampering.

### Step 2: Inbound Purchase Order Matching
1. In Nexus ERP, navigate to **Procurement & Supply &rarr; Purchase Orders**.
2. Locate the issued PO matching the vendor delivery document.
3. Click **📥 Receive Goods (GRN)**.

### Step 3: Physical Item Verification & Batch Tagging
1. Count delivered item quantities against PO lines.
2. Scan or record manufacturer serial numbers and expiration dates for perishable items.
3. Assign an internal batch lot code (e.g. `LOT-2026-08-A`).

### Step 4: Posting the Goods Receipt Note (GRN)
1. Input verified quantities into the GRN receipt line form.
2. Click **Confirm Inbound Receipt**.
3. The system executes an atomic transaction:
   - Increments `StockLevel.quantity_on_hand` at the destination warehouse.
   - Pushes a new `StockValuationLayer` into the FIFO cost queue with the exact purchase unit cost.
   - Updates the Purchase Order status to `received` or `partially_received`.
   - Dispatches an automated notification to Purchasing.
