# Standard Operating Procedure (SOP-07): Employee Expense Claim Auditing & Reimbursement

## 1. Purpose & Scope
This SOP defines the verification criteria for employee out-of-pocket business expense claims, per diem threshold compliance, receipt image validations, and treasury disbursement clearing.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Claim Submission by Employee
1. Employee navigates to **Expenses & Reimbursements &rarr; 🧾 My Expenses &rarr; + New Claim**.
2. Input business purpose, date, and attach itemized receipt images.
3. Click **Submit for Review**.

### Step 2: Automated Compliance Policy Audit
1. The `ExpensePolicyValidator` automatically evaluates each line item:
   - **Meal Threshold**: Daily meals $> \$125.00$ are flagged as policy violations.
   - **Lodging Threshold**: Nightly hotel rate $> \$350.00$ is flagged as policy violation.
   - **High-Value Signoff**: Items $\ge \$1,000.00$ trigger mandatory Controller approval.

### Step 3: Managerial Review & Approval
1. Direct manager reviews receipts and business rationale.
2. If compliant, manager clicks **✓ Approve Claim**. If non-compliant, manager inputs rejection reason and returns to claimant.

### Step 4: Accounting Disbursement Clearing
1. Accounts Payable clerk reviews approved claim queue.
2. Click **💵 Process Reimbursement**.
3. The system generates an electronic ACH payment to the employee's bank account and records the double-entry voucher:
   - Debit: Travel & Operating Expense (`6400`)
   - Credit: Operating Bank Account (`1020`)
