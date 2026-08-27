# Nexus ERP - Data Dictionary & Database Schema Reference

This document provides a comprehensive data dictionary for all database entities across all 22 registered applications within the Nexus ERP platform.

---

## 1. Core Platform Entities (`apps.core`)

### 1.1. `SequenceGenerator`
Manages contiguous, atomic transaction identifier sequences with row-level locking.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Internal surrogate key |
| `code` | CharField(50) | No | Unique, Index | Sequence code key (e.g. `INV`, `SO`, `PO`, `JV`) |
| `name` | CharField(100) | No | | Human-readable sequence description |
| `prefix` | CharField(20) | No | | Prefix added to identifiers (e.g. `INV-2026-`) |
| `suffix` | CharField(20) | Yes | | Optional suffix (e.g. `-HQ`) |
| `next_number` | IntegerField | No | Default: 1 | Next sequential integer counter |
| `padding_length`| IntegerField | No | Default: 4 | Number of digits to pad counter (e.g. 4 -> `0001`) |
| `created_at` | DateTimeField | No | Auto | Timestamp of record creation |
| `updated_at` | DateTimeField | No | Auto | Timestamp of last sequence update |

---

## 2. Identity, RBAC & Accounts (`apps.accounts`)

### 2.1. `User`
Extended custom user authentication model.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | User unique surrogate identifier |
| `username` | CharField(150) | No | Unique, Index | Login handle |
| `email` | EmailField(254) | No | Unique, Index | User corporate email address |
| `first_name` | CharField(150) | Yes | | First name |
| `last_name` | CharField(150) | Yes | | Last name / surname |
| `phone_number`| CharField(30) | Yes | | Mobile or direct contact telephone |
| `is_staff` | BooleanField | No | Default: False | Access to administrative portals |
| `is_active` | BooleanField | No | Default: True | Account active status |
| `failed_login_attempts` | IntegerField | No | Default: 0 | Counter for failed logins |
| `is_locked_out`| BooleanField | No | Default: False | Lockout defense flag |
| `lockout_until` | DateTimeField | Yes | | Timestamp when lockout expires |
| `last_login_ip` | GenericIPAddressField | Yes | | IP address of most recent login |

### 2.2. `Role` & `UserRole`
Role definitions and polymorphic user assignments.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `name` | CharField(100) | No | Unique | Human-readable role title |
| `code` | CharField(50) | No | Unique, Index | Unique role mnemonic (e.g. `CONTROLLER`) |
| `permissions` | JSONField | No | Default: `{}` | Fine-grained JSON permission map |
| `is_system_role` | BooleanField | No | Default: False | Immutable core platform role |

---

## 3. Organization & Multi-Branch (`apps.organization`)

### 3.1. `Company`
Root enterprise legal entity.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Company surrogate key |
| `name` | CharField(200) | No | Unique | Commercial brand / trade name |
| `legal_name` | CharField(250) | No | | Registered legal corporate name |
| `tax_identifier`| CharField(50) | Yes | | Employer Identification Number (EIN) / VAT ID |
| `base_currency_id` | ForeignKey | No | Currency(id) | Functional reporting currency |
| `fiscal_year_start_month` | IntegerField | No | Default: 1 | Month number (1-12) starting fiscal year |

### 3.2. `Branch`
Physical operating branch locations and facilities.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Branch surrogate key |
| `company_id` | ForeignKey | No | Company(id) | Parent enterprise company |
| `code` | CharField(30) | No | Unique, Index | Branch identifier code |
| `name` | CharField(150) | No | | Facility name |
| `city` | CharField(100) | No | | Physical location city |
| `is_headquarters` | BooleanField | No | Default: False | Global HQ designation |

### 3.3. `Department`
Organizational functional units structured in a parent-child tree.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Department surrogate key |
| `company_id` | ForeignKey | No | Company(id) | Parent enterprise company |
| `code` | CharField(30) | No | Unique, Index | Department code (e.g. `DEP-ENG`) |
| `name` | CharField(150) | No | | Department title |
| `parent_department_id` | ForeignKey | Yes | Department(id) | Self-referencing recursive parent |
| `manager_id` | ForeignKey | Yes | Employee(id) | Assigned department director |

---

## 4. Human Capital Management (`apps.employees`, `apps.attendance`, `apps.leave_management`, `apps.payroll`)

### 4.1. `Employee`
Master staff member profile and employment contract.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Employee surrogate key |
| `user_id` | OneToOneField | Yes | User(id) | Linked platform authentication account |
| `employee_number` | CharField(30) | No | Unique, Index | Corporate employee badge ID |
| `first_name` | CharField(100) | No | | Given name |
| `last_name` | CharField(100) | No | | Surname |
| `email` | EmailField(254) | No | Unique, Index | Work email address |
| `branch_id` | ForeignKey | No | Branch(id) | Assigned physical office branch |
| `department_id` | ForeignKey | No | Department(id) | Assigned functional department |
| `job_position_id` | ForeignKey | No | JobPosition(id)| Assigned job title and salary grade |
| `manager_id` | ForeignKey | Yes | Employee(id) | Direct line manager |
| `salary` | DecimalField(12,2) | No | | Annual base gross salary |
| `hire_date` | DateField | No | | Official start date |
| `status` | CharField(20) | No | Default: 'active'| Employment status (active/on_leave/terminated) |

### 4.2. `AttendanceRecord`
Daily employee shift attendance punch logs.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Record surrogate key |
| `employee_id` | ForeignKey | No | Employee(id) | Target employee |
| `shift_id` | ForeignKey | Yes | Shift(id) | Assigned work shift |
| `date` | DateField | No | Index | Attendance calendar date |
| `check_in` | DateTimeField | Yes | | Timestamp of arrival punch |
| `check_out` | DateTimeField | Yes | | Timestamp of departure punch |
| `total_hours` | DecimalField(5,2)| No | Default: 0.00 | Total duration in hours |
| `regular_hours`| DecimalField(5,2)| No | Default: 0.00 | Standard regular working hours |
| `overtime_hours`| DecimalField(5,2)| No | Default: 0.00 | Computed overtime hours |
| `late_minutes` | IntegerField | No | Default: 0 | Minutes late past shift grace period |
| `status` | CharField(20) | No | | Status (present/absent/late/half_day) |

### 4.3. `PayrollPeriod` & `Payslip`
Periodic batch payroll calculation runs and itemized payslips.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Payslip surrogate key |
| `payroll_period_id` | ForeignKey | No | PayrollPeriod(id)| Associated monthly batch run |
| `employee_id` | ForeignKey | No | Employee(id) | Paid employee |
| `basic_salary` | DecimalField(12,2)| No | | Basic monthly gross salary component |
| `allowances_total`| DecimalField(12,2)| No | Default: 0.00 | Living & housing allowances |
| `gross_salary` | DecimalField(12,2)| No | | Total gross earnings |
| `income_tax` | DecimalField(12,2)| No | Default: 0.00 | Progressive PAYE income tax withholding |
| `deductions_total`| DecimalField(12,2)| No | Default: 0.00 | FICA, health & voluntary deductions |
| `net_salary` | DecimalField(12,2)| No | | Disbursed take-home pay |
| `status` | CharField(20) | No | Default: 'draft' | Status (draft/approved/paid) |

---

## 5. Inventory & Supply Chain (`apps.products`, `apps.inventory`, `apps.procurement`)

### 5.1. `Product`
Master merchandise, hardware, and service catalog.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Product surrogate key |
| `sku` | CharField(50) | No | Unique, Index | Stock Keeping Unit code |
| `name` | CharField(200) | No | Index | Product trade name |
| `category_id` | ForeignKey | Yes | ProductCategory(id)| Item category classification |
| `uom_id` | ForeignKey | Yes | UnitOfMeasure(id)| Unit of measurement (each/box/kg) |
| `cost_price` | DecimalField(12,2)| No | | Standard acquisition cost |
| `selling_price` | DecimalField(12,2)| No | | Standard retail/wholesale price |
| `barcode` | CharField(50) | Yes | Index | EAN-13 or Code-128 barcode |
| `status` | CharField(20) | No | Default: 'active' | Catalog status (active/archived) |

### 5.2. `StockLevel` & `StockValuationLayer`
Multi-warehouse stock on hand and FIFO cost valuation layers.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Valuation layer surrogate key |
| `stock_level_id` | ForeignKey | No | StockLevel(id) | Target warehouse stock level |
| `batch_number` | CharField(50) | No | Index | Unique batch / lot identifier |
| `initial_quantity`| DecimalField(12,2)| No | | Inbound receipt quantity |
| `remaining_quantity`| DecimalField(12,2)| No | | Unconsumed available quantity |
| `unit_cost` | DecimalField(12,2)| No | | Exact acquisition cost per unit |
| `received_at` | DateTimeField | No | Auto | Receipt timestamp for FIFO order |
| `expiration_date`| DateField | Yes | Index | Shelf-life expiry date for FEFO |

---

## 6. Financial Ledger & Accounting (`apps.accounting`)

### 6.1. `Account` (Chart of Accounts)
Master financial general ledger accounts.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Account surrogate key |
| `company_id` | ForeignKey | No | Company(id) | Operating company entity |
| `code` | CharField(20) | No | Index | Numerical account code (e.g. `1010`) |
| `name` | CharField(150) | No | | Account title |
| `account_type` | CharField(20) | No | | ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE |
| `subtype` | CharField(30) | No | | CASH_BANK, AR, AP, INVENTORY, OPEX, etc. |
| `balance_debit` | DecimalField(15,2)| No | Default: 0.00 | Total accumulated debits |
| `balance_credit`| DecimalField(15,2)| No | Default: 0.00 | Total accumulated credits |

### 6.2. `JournalEntry` & `JournalEntryLine`
Double-entry voucher transactions.

| Column Name | Data Type | Nullable | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | BigAutoField | No | Primary Key | Journal line surrogate key |
| `journal_entry_id`| ForeignKey | No | JournalEntry(id)| Parent balanced voucher |
| `account_id` | ForeignKey | No | Account(id) | Target ledger account |
| `debit_amount` | DecimalField(15,2)| No | Default: 0.00 | Line debit amount (Dr) |
| `credit_amount` | DecimalField(15,2)| No | Default: 0.00 | Line credit amount (Cr) |
| `description` | CharField(255) | Yes | | Line item transaction memo |
| `partner_name` | CharField(150) | Yes | | Associated customer/supplier name |
