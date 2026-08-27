# Technical Specification: Double-Entry Financial Accounting & General Ledger (App 12)

## 1. Module Overview
The Accounting subsystem (`apps.accounting`) provides core double-entry General Ledger bookkeeping, Chart of Accounts (COA) maintenance, Journal Voucher (JV) posting, automated Bank Reconciliation, multi-currency FX mark-to-market revaluation, and statutory financial statements.

---

## 2. Data Models & Entity Schemas

### 2.1. `Account` (Chart of Accounts)
- `code` (CharField, Indexed): Standard 4-digit code (e.g. `1010`).
- `name` (CharField): Account description.
- `account_type`: `ASSET`, `LIABILITY`, `EQUITY`, `REVENUE`, `EXPENSE`.
- `subtype`: `CASH_BANK`, `ACCOUNTS_RECEIVABLE`, `INVENTORY`, `ACCOUNTS_PAYABLE`, `OPERATING_REVENUE`, `COST_OF_GOODS_SOLD`, `OPERATING_EXPENSE`.
- `balance_debit`, `balance_credit` (DecimalField): Accumulated ledger totals.

### 2.2. `JournalEntry` & `JournalEntryLine`
- `entry_number` (CharField, Unique): Voucher code (e.g. `JV-2026-0001`).
- `entry_type`: `GENERAL`, `SALES`, `PURCHASE`, `PAYROLL`, `BANK`, `CLOSING`.
- `is_posted`, `is_balanced` (BooleanField).
- `total_debit`, `total_credit` (DecimalField).

---

## 3. Mathematical & Algorithmic Engines

### 3.1. Double-Entry Balancing Invariant
$$\sum_{i=1}^{n} \text{Debit Amount}_i = \sum_{i=1}^{n} \text{Credit Amount}_i > 0$$
Enforced programmatically by `DoubleEntryEngine.create_journal_entry()`.

### 3.2. Automated Bank Reconciliation Matcher
Calculates discrepancy variances:
$$\text{Reconciliation Variance} = \text{Ending Bank Statement Balance} - (\text{Opening Ledger Balance} + \text{Cleared Deposits} - \text{Cleared Checks})$$

### 3.3. Multi-Currency FX Revaluation Engine
Calculates unrealized mark-to-market gains and losses on foreign currency accounts:
$$\text{Unrealized FX Variance} = (\text{Foreign Balance} \times \text{Spot Rate}) - (\text{Foreign Balance} \times \text{Booked Rate})$$
