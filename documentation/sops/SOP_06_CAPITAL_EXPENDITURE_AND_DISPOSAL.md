# Standard Operating Procedure (SOP-06): Fixed Capital Asset Acquisition & Disposal

## 1. Purpose & Scope
This SOP defines the accounting and operational guidelines for purchasing capital equipment, registering asset barcode tags, generating depreciation schedules, logging repairs, testing for impairment, and recording capital gains/losses upon retirement or disposal.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Capital Expenditure (CapEx) Authorization
1. Department lead submits CapEx requisition for equipment exceeding corporate capitalization threshold ($2,500.00).
2. Finance Controller reviews budget availability and issues PO.

### Step 2: Asset Tagging & System Registration
1. Upon physical arrival at IT / Maintenance facility, affix physical barcode tag.
2. In Nexus ERP, navigate to **Assets & Maintenance &rarr; Capital Assets Register &rarr; + Register Asset**.
3. Input Asset Code (e.g. `AST-00145`), Serial Number, Purchase Cost, Purchase Date, Useful Life in Years (e.g. 5 Years), and Estimated Salvage Value (e.g. 10%).
4. Click **Register Asset**.

### Step 3: Custody Assignment
1. Click **👤 Assign to Employee**.
2. Select staff recipient and record handover physical condition.

### Step 4: Asset Retirement & Disposal
1. When an asset reaches end-of-life or is sold to a third party:
2. Navigate to asset detail and click **⚙ Disposal Valuation**.
3. Input Net Sale Proceeds (e.g. `$1,500.00`).
4. The system calculates Net Gain or Loss:
   $$\text{Gain / Loss} = \text{Sale Proceeds} - \text{Current Carrying Book Value}$$
5. System marks asset as `disposed` and posts disposal journal entry to General Ledger:
   - Debit: Bank Account (`1020`)
   - Debit: Accumulated Depreciation (`1510`)
   - Credit: Fixed Asset (`1500`)
   - Debit/Credit: Gain/Loss on Asset Disposal (`6800`)
