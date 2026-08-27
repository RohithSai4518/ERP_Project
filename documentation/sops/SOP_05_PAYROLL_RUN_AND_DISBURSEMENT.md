# Standard Operating Procedure (SOP-05): Monthly Payroll Calculation & Direct Deposit

## 1. Purpose & Scope
This SOP defines the monthly timeline and operational protocol for validating employee timesheets, calculating progressive tax withholdings, processing monthly payroll batches, generating NACHA direct deposit files, and posting salaries expense vouchers.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Timesheet & Leave Freeze (25th of Month)
1. HR locks attendance registers and verifies all shift punch anomaly corrections.
2. Confirm approved PTO leave requests for the period.

### Step 2: Batch Calculation & Draft Run (26th of Month)
1. Navigate to **Payroll & Compensation &rarr; Payroll Periods**.
2. Select the current monthly period (e.g. `PP-2026-08`) in `draft` status.
3. Click **⚡ Process Batch**.
4. The `PayrollService` executes calculation for each active employee:
   - Evaluates basic monthly salary component.
   - Evaluates housing/transport allowances and bonuses.
   - Calculates progressive federal marginal income tax withholdings.
   - Computes FICA (Social Security & Medicare) deductions.
   - Derives net take-home pay.

### Step 3: Executive Review & Variance Audit (27th of Month)
1. CFO or HR Director reviews aggregate totals:
   - Total Gross Earnings
   - Total Statutory Taxes Withheld
   - Total Net Disbursed
2. Compare variance against previous month's total ($< 5\%$ variance expected unless new hires joined).

### Step 4: Electronic Direct Deposit & General Ledger Post (28th of Month)
1. Click **Export NACHA ACH File**.
2. Upload the resulting 94-column ACH file to the corporate banking portal for electronic direct deposit.
3. Click **Close & Disburse**. The system automatically posts a balanced double-entry voucher to the General Ledger:
   - Debit: Salaries & Benefits Expense (`6010`)
   - Credit: Tax Withholdings Payable (`2110`)
   - Credit: Operating Bank Account (`1020`)
