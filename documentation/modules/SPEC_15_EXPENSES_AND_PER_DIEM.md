# Technical Specification: Employee Expenses & Per Diem Compliance (App 15)

## 1. Module Overview
The Expenses subsystem (`apps.expenses`) manages staff reimbursement claims, receipt line itemization, corporate per diem policy compliance verification, automated OCR receipt text parsing, and treasury disbursement clearing.

---

## 2. Data Models & Entity Schemas

### 2.1. `ExpenseCategory` & `ExpenseClaim`
- `claim_code` (CharField, Unique): Claim ID (e.g. `EXP-2026-0001`).
- `employee` (ForeignKey): Submitting staff member.
- `title`, `claim_date` (CharField / DateField).
- `total_amount` (DecimalField).
- `status`: `draft`, `submitted`, `approved`, `rejected`, `paid`.

### 2.2. `ExpenseItem`
- `merchant_name` (CharField).
- `amount`, `tax_amount` (DecimalField).
- `receipt_file` (FileField): Uploaded document or photo.

---

## 3. Algorithmic Policy Engine & OCR Extraction

### 3.1. Policy Compliance Rules
The `ExpensePolicyValidator` asserts:
- **Per Diem Meals**: Daily total meal expenses $\le \$125.00$.
- **Nightly Lodging**: Hotel nightly rate $\le \$350.00$.
- **High-Value Item**: Single receipt $\ge \$1,000.00$ triggers mandatory CFO controller signoff.

### 3.2. OCR Parsing Engine
Uses regular expression heuristic matchers to extract merchant names, ISO transaction dates, subtotals, and sales tax totals from raw scanned text.
