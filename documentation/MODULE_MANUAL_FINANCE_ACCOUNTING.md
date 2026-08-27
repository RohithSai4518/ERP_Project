# Nexus ERP - Financial Accounting & Ledger Operations Manual

This manual details the standard accounting principles, double-entry mechanics, period close workflows, and financial report interpretations implemented within Nexus ERP.

---

## Chapter 1: Master Chart of Accounts (COA) Structure

### 1.1. Account Classification Taxonomy
Nexus ERP utilizes a standard 4-digit numeric Chart of Accounts based on GAAP / IFRS accounting standards:

```
[1000 - 1999] ASSETS
  ├── 1010 - 1099: Cash & Cash Equivalents (Vault Cash, Operating Bank, Treasury Reserve)
  ├── 1100 - 1199: Accounts Receivable & Allowances for Doubtful Accounts
  ├── 1200 - 1299: Merchandise & Component Inventory
  └── 1500 - 1599: Property, Plant & Equipment (PPE) & Accumulated Depreciation

[2000 - 2999] LIABILITIES
  ├── 2010 - 2099: Trade Accounts Payable (A/P)
  ├── 2100 - 2199: Accrued Payroll & Statutory Tax Withholdings Payable
  ├── 2200 - 2299: Sales & VAT Taxes Collected Payable
  └── 2500 - 2599: Long-Term Debt & Bank Credit Facilities

[3000 - 3999] EQUITY
  ├── 3010: Common Stock & Paid-In Capital
  └── 3020: Retained Earnings - Accumulated Prior Years

[4000 - 4999] REVENUES
  ├── 4010: Software & Cloud Licensing Revenue
  ├── 4020: Hardware & Equipment Sales
  └── 4030: Professional Consulting Services

[5000 - 5999] COST OF GOODS SOLD (COGS)
  ├── 5010: Cost of Merchandise & Hardware Sold
  └── 5020: Inbound Freight & Duty Charges

[6000 - 6999] OPERATING EXPENSES (OPEX)
  ├── 6010: Executive, Engineering & Staff Salaries
  ├── 6020: Employer FICA, Medical & Pension Benefits
  ├── 6100: Facilities Rent & Utilities
  ├── 6200: Cloud Hosting & Data Center Infrastructure
  ├── 6300: Sales Marketing & Advertising
  ├── 6400: Business Travel, Lodging & Meals
  └── 6500: Depreciation & Amortization Expense
```

---

## Chapter 2: Double-Entry Journal Entry Engine

### 2.1. Fundamental Accounting Equation & Invariant
Every transaction recorded in the Nexus ERP general ledger obeys the core double-entry invariant:
$$\sum \text{Debit Amounts} = \sum \text{Credit Amounts} > 0$$

If any journal voucher fails this equality check, the `DoubleEntryEngine` aborts the transaction with a `ValidationError`, ensuring that corrupt or unbalanced financial records can never enter the database.

### 2.2. Creating Manual Journal Vouchers (JVs)
1. Navigate to **Accounting & Ledger &rarr; General Journal Entries &rarr; + New Journal Voucher**.
2. Select **Voucher Type**: Opening Balance, General Adjustment, Depreciation, Bank Clearing, or Period Closing.
3. Enter **Effective Accounting Date** and reference document code.
4. Input debit and credit breakdown lines:
   - Select Account Code.
   - Enter Debit or Credit amount.
   - Enter memo description and counterparty partner name.
5. Review the real-time balance indicator. Click **Post to General Ledger**.

---

## Chapter 3: Automated Bank Reconciliation

### 3.1. Importing Bank Statement Feeds
1. Navigate to **Accounting &rarr; Bank Accounts &rarr; Inquire Reconciliation**.
2. Upload electronic bank statement records (CSV or OFX).
3. The `BankReconciliationEngine` performs multi-tier transaction matching:
   - **Exact Reference Match**: Identifies journal lines sharing the exact bank reference / check number.
   - **Exact Amount Match**: Matches deposits and withdrawals against unsettled general ledger lines.
   - **Timing Variance Detection**: Flags unpresented checks and deposits in transit.
4. Review matched pairs and unrecorded bank fees (e.g. wire transfer charges, merchant processing fees).
5. Click **Confirm Reconciliation**. The system marks transactions as cleared and generates adjusting journal entries for bank service charges.

---

## Chapter 4: Financial Statements & Executive Reports

### 4.1. Financial Trial Balance
The Trial Balance provides the master debit/credit equality proof across all accounts:
- **Debit Columns**: Normal debit balances for Assets and Expenses.
- **Credit Columns**: Normal credit balances for Liabilities, Equity, and Revenues.
- **Balancing Check**: Confirms Total Debits == Total Credits.

### 4.2. Income Statement (Profit & Loss / P&L)
Summarizes operating performance over a designated fiscal timeframe:
$$\text{Gross Profit} = \text{Operating Revenue} - \text{Cost of Goods Sold (COGS)}$$
$$\text{Operating Income} = \text{Gross Profit} - \text{Total Operating Expenses (OPEX)}$$
$$\text{Net Bottom-Line Income} = \text{Operating Income} + \text{Other Income} - \text{Taxes \& Interest}$$

### 4.3. Balance Sheet (Statement of Financial Position)
Presents the enterprise capitalization at a specific point in time:
$$\text{Total Assets} = \text{Total Liabilities} + \text{Total Equity}$$
- **Current Assets**: Cash, Accounts Receivable, Inventory.
- **Non-Current Assets**: Property, Plant, Equipment (net of accumulated depreciation).
- **Current Liabilities**: Accounts Payable, Accrued Payroll, Sales Tax Payable.
- **Equity**: Paid-in Capital and Retained Earnings (including current year Net Income).

### 4.4. A/R Aging Analysis Report
Categorizes outstanding customer receivables into risk aging buckets:
- **Current (0-30 Days)**: Normal credit terms.
- **31-60 Days Overdue**: Gentle payment reminders dispatched.
- **61-90 Days Overdue**: Formal credit warning notice.
- **90+ Days Past Due**: High credit risk, flagged for collections or bad-debt provisioning.
