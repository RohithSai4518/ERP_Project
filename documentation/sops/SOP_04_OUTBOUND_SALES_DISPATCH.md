# Standard Operating Procedure (SOP-04): Outbound Sales Order Fulfillment & Dispatch

## 1. Purpose & Scope
This SOP defines the operational workflow for picking, packing, FIFO inventory consumption, carrier tracking assignment, and commercial invoicing for customer sales orders.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Picking Queue & Credit Verification
1. Navigate to **Sales & Orders &rarr; Sales Orders &rarr; Confirmed Orders**.
2. Verify that the customer account is in good credit standing and not subject to a credit hold.
3. Print or access the digital **Warehouse Pick Slip**.

### Step 2: Directed Warehouse Picking
1. Warehouse pickers retrieve requested SKUs from designated bin locations.
2. The inventory engine enforces **FIFO (First-In, First-Out)** or **FEFO (First-Expired, First-Out)** lot rotation, selecting oldest valuation layers first.

### Step 3: Packing & Carrier Dispatch
1. Pack merchandise in appropriate cartons, applying bubble wrap and tamper-evident tape.
2. Generate freight carrier shipping label (FedEx, UPS, DHL, or Freight LTL).
3. In Nexus ERP, click **📦 Dispatch & Fulfill Order**.
4. Input Carrier Name (e.g. `FedEx Freight`) and Tracking Number (e.g. `FX-99881122`).

### Step 4: System Inventory Depletion & Invoicing
1. Click **Confirm Shipment**.
2. The system atomically:
   - Decrements stock from `StockLevel`.
   - Depletes consumed FIFO cost layers, recognizing exact Cost of Goods Sold (COGS).
   - Updates Sales Order status to `shipped`.
   - Automatically generates a finalized `CustomerInvoice` with calculated tax.
   - Dispatches a shipment notification email with tracking link to the customer.
