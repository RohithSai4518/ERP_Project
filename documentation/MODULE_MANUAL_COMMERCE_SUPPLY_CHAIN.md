# Nexus ERP - Commerce & Supply Chain Operations Manual

This manual provides detailed standard operating procedures (SOPs) for CRM, Product Catalog Management, Multi-Warehouse Operations, Inventory Valuation, Procurement (P2P), and Sales Fulfillment (O2C).

---

## Chapter 1: Customer Relationship Management (CRM) & Lead Pipeline

### 1.1. Lead Ingestion & Predictive Scoring
1. Inbound sales leads enter the system through web inquiries, trade shows, or direct referrals.
2. The `LeadScoringEngine` evaluates each lead on a 100-point BANT scale:
   - **Corporate Domain Verification (+15 pts)**: Verifies valid non-generic email.
   - **Executive Job Title (+15 pts)**: VP, Director, C-Level decision maker titles.
   - **Estimated Deal Scope (+30 pts)**: Deal size $\ge \$50,000$.
   - **Lead Source Origin (+20 pts)**: Verified client referrals and direct organic inquiries.
3. Leads scoring $\ge 80$ points are automatically classified as **Grade A (Sales Qualified)** and routed to designated Account Executives.

### 1.2. Opportunity Pipeline Kanban
Opportunities progress through 4 standard deal stages:
1. **Discovery & Qualification (20% Probability)**: Initial scoping calls.
2. **Technical Proposal & Demo (50% Probability)**: Solution architecture and live product demonstrations.
3. **Commercial Negotiation (80% Probability)**: Redline legal agreements and pricing negotiations.
4. **Closed / Won (100% Probability)**: Signed commercial contract, ready for Sales Order creation.

---

## Chapter 2: Product Master Catalog & Dynamic Pricing

### 2.1. Managing Products & SKUs
Every physical or digital catalog item has:
- **SKU (Stock Keeping Unit)**: Alphanumeric master identifier (e.g. `SKU-SRV-R750`).
- **Category & Brand**: Hierarchical groupings for financial reporting.
- **Unit of Measure (UOM)**: Standard unit of billing (Each, Box of 10, License Seat).
- **Cost Price & Selling Price**: Standard baseline cost basis and MSRP.
- **EAN-13 / Barcode**: Unique 13-digit retail barcode with calculated checksum.

### 2.2. Tier Pricing & Margin Guardrails
The `DynamicPricingEngine` prevents unauthorized discounting:
- **Volume Breakpoints**: E.g. Buy 10+ units &rarr; 10% discount; Buy 50+ units &rarr; 20% discount.
- **Customer Tier Concessions**: Strategic Enterprise accounts automatically receive category discounts.
- **Margin Floor Guardrail**: The system blocks transactions where the effective gross profit margin falls below 15%, requiring managerial override.

---

## Chapter 3: Multi-Warehouse Inventory & FIFO Valuation

### 3.1. Warehouse Topography & Storage Locations
- **Central Distribution Hubs**: High-capacity regional storage facilities.
- **Local Depots**: Satellite staging points for rapid delivery.
- **Aisle & Bin Locations**: Coordinate codes (`LOC-NY-A1-01`) for directed putaway and picking.

### 3.2. FIFO (First-In, First-Out) Cost Layer Accounting
Whenever goods are received, a new `StockValuationLayer` is created with the exact acquisition cost:
- **Stock Receipt**: Increments quantity on hand and pushes a cost layer into the queue.
- **Stock Issue (Sales Fulfillment)**: Consumes layers in strict chronological order, calculating exact Cost of Goods Sold (COGS) and writing down the balance sheet inventory value.

### 3.3. Inter-Warehouse Transfers
1. Create a `StockTransfer` specifying origin warehouse and destination hub.
2. Add transfer line items and quantities.
3. Click **Execute Transfer**. The system executes an atomic transaction:
   - Decrements stock from source warehouse and consumes corresponding FIFO layers.
   - Increments stock at destination hub and creates new valuation layers with preserved cost bases.
   - Generates audit ledger entries in `StockMovement`.

---

## Chapter 4: Procure-to-Pay (P2P) Lifecycle

### 4.1. Purchase Order Creation & Vendor Communication
1. Navigate to **Procurement &rarr; Purchase Orders &rarr; + Create PO**.
2. Select approved vendor supplier and destination fulfillment warehouse.
3. Add ordered items, quantities, and negotiated unit prices.
4. Issue PO to vendor via PDF/Email.

### 4.2. Goods Receipt Note (GRN) & Physical Inspection
1. When delivery arrives, warehouse staff open the PO and click **📥 Receive Goods (GRN)**.
2. Enter the supplier delivery note number and verify physical item counts against packing slips.
3. System posts a `GoodsReceiptNote`, updates warehouse stock levels, and flags the PO as `received` or `partially_received`.

### 4.3. 3-Way Match Vendor Bill Verification
1. Finance receives the supplier invoice.
2. Click **🧾 Generate 3-Way Match Bill**.
3. `ProcurementService` verifies equality: $\text{PO Qty} = \text{GRN Qty} = \text{Invoice Qty}$.
4. Upon approval, the system posts the vendor bill to Accounts Payable.

---

## Chapter 5: Order-to-Cash (O2C) Fulfillment

### 5.1. Sales Orders & Warehouse Dispatch
1. Confirmed sales orders enter the fulfillment queue.
2. Warehouse staff click **📦 Dispatch & Fulfill Order**.
3. The system verifies stock availability, deducts quantities from the warehouse inventory, deducts FIFO cost layers, and records the shipment tracking number.

### 5.2. Invoicing & Receivable Settlement
1. Click **💳 Generate Customer Invoice**. The system calculates sales tax based on branch jurisdiction and produces an official Tax Invoice.
2. Customer settles invoice via ACH wire or check.
3. Finance clicks **💰 Record Payment**, entering transaction reference number. The invoice status updates to `paid` and the General Ledger accounts receivable balance is cleared.
