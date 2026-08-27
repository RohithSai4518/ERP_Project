# Standard Operating Procedure (SOP-02): Month-End Financial Accounting Close

## 1. Purpose & Scope
This SOP specifies the protocol for executing monthly General Ledger closes, verifying double-entry trial balance equilibrium, running bank reconciliations, posting fixed asset depreciation vouchers, and producing GAAP/IFRS financial reports.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Subledger Transactions Cutoff (Working Day -1)
1. Ensure all warehouse shipments for the month have generated finalized customer sales invoices.
2. Ensure all received vendor purchase orders have completed 3-way matching and vendor bill postings.
3. Ensure employee expense claims and monthly payroll disbursements are posted to the ledger.

### Step 2: Automated Bank Statement Reconciliation (Working Day 1)
1. Navigate to **Accounting & Ledger &rarr; Bank Accounts &rarr; Inquire Reconciliation**.
2. Import MT940 / CSV electronic bank statements for all active bank accounts.
3. Review auto-matched lines and clear outstanding items.
4. Record adjusting journal entries for unrecorded bank fees, interest income, or merchant fees.

### Step 3: Fixed Asset Depreciation Posting (Working Day 2)
1. Navigate to **Assets & Maintenance &rarr; Depreciation Engine**.
2. Click **⚡ Generate Monthly Depreciation Vouchers**.
3. Review debit to *Depreciation Expense (6500)* and credit to *Accumulated Depreciation (1510)*.
4. Post the generated journal entries.

### Step 4: Multi-Currency Unrealized FX Mark-to-Market (Working Day 2)
1. Navigate to **Accounting &rarr; Currency Revaluation**.
2. Input current period-end spot exchange rates for all foreign currencies (EUR, GBP, CAD, JPY).
3. Post the calculated unrealized FX gain/loss adjustment vouchers.

### Step 5: Trial Balance Review & Period Lock (Working Day 3)
1. Navigate to **Reports & Analytics &rarr; Trial Balance**.
2. Assert **Total Debits == Total Credits** ($\sum \text{Dr} = \sum \text{Cr}$).
3. Generate Income Statement (P&L) and Balance Sheet.
4. Lock the accounting period to prevent retroactive transaction modifications.
