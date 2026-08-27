# Standard Operating Procedure (SOP-09): Physical Inventory Cycle Counting & Stock Audits

## 1. Purpose & Scope
This SOP specifies the methodology for executing ABC cycle counts and annual full physical inventory stock takes, reconciling stock variances, and posting inventory adjustment write-offs.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Daily ABC Cycle Count Queue Generation
1. In Nexus ERP, navigate to **Inventory & Warehouse &rarr; Cycle Counting**.
2. Generate the daily count quota:
   - **Class A Items**: High-value items counted monthly.
   - **Class B Items**: Moderate-value items counted quarterly.
   - **Class C Items**: Low-value bulk items counted semi-annually.

### Step 2: Physical Count Execution
1. Warehouse auditors perform blind counts without viewing expected system balances.
2. Auditors record physical counts using barcode scanners or audit count sheets.

### Step 3: Variance Investigation & Tolerance
1. Enter physical counts into Nexus ERP.
2. The system flags lines where $|\text{Physical Count} - \text{System On Hand}| > 0$.
3. Any variance exceeding $\$500.00$ requires secondary recount by the Warehouse Lead.

### Step 4: Posting Inventory Adjustment Journal
1. Click **Post Count Reconciliation**.
2. The system adjusts `StockLevel.quantity_on_hand` to match physical count.
3. Automatically posts inventory adjustment journal voucher to the General Ledger:
   - If Shortage (Loss): Debit *Inventory Shrinkage Loss (5090)*, Credit *Inventory (1200)*.
   - If Surplus (Gain): Debit *Inventory (1200)*, Credit *Inventory Gain (5095)*.
