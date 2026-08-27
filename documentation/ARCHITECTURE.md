# Nexus ERP - Enterprise Architecture & Systems Design Manual

## 1. Executive Summary & Architectural Overview

Nexus ERP is an enterprise-grade, modular, production-style Enterprise Resource Planning (ERP) platform built entirely with Python 3.12 and Django 5.x. The platform provides unified, end-to-end operational visibility across 22 core business domains ranging from Human Resources and Multi-Tier Progressive Payroll to Supply Chain Logistics, Procure-to-Pay (P2P), Order-to-Cash (O2C), Double-Entry Financial Accounting, Capital Asset Depreciation, Project Management, Customer Support, and Real-Time Executive Analytics.

```
+-----------------------------------------------------------------------------------+
|                               NEXUS ERP ECOSYSTEM                                 |
+-----------------------------------------------------------------------------------+
|                                                                                   |
|  [ HUMAN CAPITAL ]        [ COMMERCE & SUPPLY CHAIN ]     [ FINANCE & LEDGER ]    |
|  * Accounts & RBAC        * CRM & Pipelines               * Chart of Accounts     |
|  * Organization Tree      * Products & Tier Pricing       * Double-Entry Journal  |
|  * Employees & Staff      * Multi-Warehouse Inventory     * Accounts Receivable   |
|  * Attendance & Shifts    * FIFO Valuation Ledger         * Accounts Payable      |
|  * Leave Allocations      * Procurement & 3-Way Match     * Bank Reconciliation   |
|  * Progressive Payroll    * Sales Orders & Dispatch       * P&L / Balance Sheet   |
|                                                                                   |
|  [ OPERATIONS & GOVERNANCE ]          [ PLATFORM SERVICES ]                       |
|  * Projects & EVM Metrics             * REST API v1 (JWT/Session)                 |
|  * Fixed Assets Depreciation          * Outbound Webhook Dispatcher               |
|  * Expense Claims & Per Diem          * Real-Time In-App Notifications           |
|  * Customer Support & SLAs            * Security Audit Trail (JSON Diffs)         |
|  * Executive KPI Dashboards           * Streaming CSV/Excel Export Center         |
|                                                                                   |
+-----------------------------------------------------------------------------------+
```

---

## 2. Guiding Architectural Principles

### 2.1. Strict License Integrity & Zero-Pollution Policy
Nexus ERP adheres strictly to a 100% Permissive Open Source License mandate:
- **Strictly Zero GPL**: No GPLv2, GPLv3, AGPL, or LGPL licensed dependencies, snippets, or tools are permitted.
- **Strictly Zero Apache-2.0**: No Apache-licensed components or dependencies exist in the repository.
- **Permissive Foundation**: All external libraries utilized belong exclusively to the MIT, BSD 2/3-Clause, ISC, PSF, and HPND families.
- **Automated License Gatekeeper**: The CI/CD pipeline executes `python scripts/check_licenses.py` on every commit to inspect dependencies.

### 2.2. Monolithic Modular Architecture
Rather than introducing distributed microservices with complex distributed transactions and network latency overhead, Nexus ERP utilizes a structured **Modular Monolith**:
- Each business domain resides in an isolated Django app within `apps/<module_name>/`.
- Each app encapsulates its own domain models, validation forms, services layer, view controllers, URL routes, administrative interface, and REST API serializers.
- Cross-module operations (e.g. Sales Order triggering Inventory stock issue and General Ledger journal entry) are orchestrated via dedicated service classes (`InventoryService`, `DoubleEntryEngine`, `SalesOrderFulfillmentService`).

### 2.3. Transactional Integrity & Database Locking
Enterprise financial and inventory records must never suffer from race conditions or phantom updates:
1. **Contiguous Identifier Sequencing**: `apps.core.services.NumberingSequenceService` acquires row-level pessimistic database locks (`select_for_update()`) on sequence generator records to guarantee contiguous, non-overlapping transaction codes (`INV-2026-0001`, `PO-2026-0001`).
2. **Double-Entry Financial Balancing**: The `DoubleEntryEngine` validates `sum(Debit) == sum(Credit) > 0` before committing any `JournalEntryLine` records within an atomic database transaction (`@transaction.atomic`).
3. **Pessimistic Inventory Locking**: When consuming stock layers, `InventoryService` acquires `select_for_update()` on `StockLevel` and `StockValuationLayer` to guarantee that inventory on hand cannot drop below zero in high-concurrency environments.

---

## 3. Database Schema & Data Models

### 3.1. Entity Relationship Highlights

```mermaid
erDiagram
    COMPANY ||--o{ BRANCH : owns
    COMPANY ||--o{ DEPARTMENT : structures
    COMPANY ||--o{ ACCOUNT : establishes
    DEPARTMENT ||--o{ EMPLOYEE : assigns
    EMPLOYEE ||--o{ ATTENDANCE : logs
    EMPLOYEE ||--o{ LEAVE_ALLOCATION : receives
    EMPLOYEE ||--o{ PAYSLIP : generates

    PRODUCT ||--o{ STOCK_LEVEL : tracks
    WAREHOUSE ||--o{ STOCK_LEVEL : houses
    STOCK_LEVEL ||--o{ STOCK_VALUATION_LAYER : consists_of

    SUPPLIER ||--o{ PURCHASE_ORDER : receives
    PURCHASE_ORDER ||--o{ GOODS_RECEIPT : fulfills
    GOODS_RECEIPT ||--o{ SUPPLIER_INVOICE : matches

    CUSTOMER ||--o{ SALES_ORDER : places
    SALES_ORDER ||--o{ CUSTOMER_INVOICE : bills
    CUSTOMER_INVOICE ||--o{ PAYMENT_RECEIPT : settles

    JOURNAL_ENTRY ||--o{ JOURNAL_ENTRY_LINE : aggregates
    ACCOUNT ||--o{ JOURNAL_ENTRY_LINE : records
```

---

## 4. Core Subsystem Workflows

### 4.1. Procure-to-Pay (P2P) 3-Way Match Workflow
1. **Purchase Requisition**: Department lead creates an internal purchase requisition for needed materials.
2. **Purchase Order Creation**: Purchasing buyer approves requisition and generates a formal `PurchaseOrder` sent to the vendor.
3. **Goods Receipt Note (GRN)**: When goods physically arrive at the warehouse, warehouse staff inspect quantities, assign lot numbers, and generate a `GoodsReceiptNote`. This immediately increments `StockLevel.quantity_on_hand` and inserts a new FIFO `StockValuationLayer`.
4. **Vendor Bill 3-Way Matching**: Finance receives the vendor invoice. `ProcurementService` verifies that:
   - Ordered Quantities (PO) == Received Quantities (GRN) == Billed Quantities (Invoice).
   - Agreed PO Unit Price == Invoiced Unit Price.
5. **Ledger Posting & Payment**: Once approved, a Journal Entry debits Inventory / Expense and credits Accounts Payable.

### 4.2. Order-to-Cash (O2C) Workflow
1. **Sales Quotation**: Sales representative prepares a commercial quotation with valid-until deadlines and customer tier discounts.
2. **Sales Order Confirmation**: Prospect accepts quotation, converting it into a confirmed `SalesOrder`.
3. **Fulfillment / Dispatch**: Warehouse dispatches items. `InventoryService.record_issue()` runs FIFO valuation consumption, calculating exact Cost of Goods Sold (COGS).
4. **Commercial Tax Invoicing**: `SalesOrderFulfillmentService` issues a `CustomerInvoice` with calculated tax liabilities.
5. **Receivable Settlement**: Payment is received via check, wire, or card, generating a `PaymentReceipt` and clearing the invoice.

### 4.3. Double-Entry General Ledger Posting Mechanics
Every commercial transaction within Nexus ERP flows into the immutable General Ledger:

| Transaction Event | Debit Account (Dr) | Credit Account (Cr) |
| :--- | :--- | :--- |
| **Customer Invoice Issued** | Accounts Receivable (1100) | Sales Revenue (4010) + Sales Tax Payable (2200) |
| **Customer Payment Received** | Operating Bank Account (1020) | Accounts Receivable (1100) |
| **Supplier Bill Incurred** | Finished Goods Inventory (1200) | Accounts Payable (2010) |
| **Supplier Bill Paid** | Accounts Payable (2010) | Operating Bank Account (1020) |
| **Monthly Payroll Disbursement** | Salaries Expense (6010) | Bank Account (1020) + Tax Withholding Payable (2110) |
| **Fixed Asset Depreciation** | Depreciation Expense (6500) | Accumulated Depreciation (1510) |

---

## 5. Security, Authentication & Access Control

### 5.1. Role-Based Access Control (RBAC)
Nexus ERP implements a role-based permission matrix:
- **`SUPERADMIN`**: Unrestricted master access across all ERP submodules, audit diffs, and settings.
- **`EXECUTIVE`**: Read-only high-level visibility into financial statements, KPI cockpits, and headcount reports.
- **`FINANCE_CONTROLLER`**: General ledger posting, journal entries, trial balance, tax returns, bank reconciliations.
- **`SALES_MANAGER`**: CRM pipeline, customer credit limit overrides, sales quotations, and commercial invoices.
- **`WAREHOUSE_LEAD`**: Stock transfers, goods receipts, stock variance adjustments, and dispatch fulfillment.
- **`HR_MANAGER`**: Employee master records, job positions, leave requests, attendance logs, and payroll batch runs.
- **`EMPLOYEE_SELF_SERVICE`**: Personal profile, punch clock, my leave balances, payslip viewer, and expense claims.

### 5.2. Defense-in-Depth Security Controls
- **Account Lockout Protection**: Automatic account lockout after 5 consecutive failed authentication attempts.
- **Session Security**: HTTP-only, secure cookies with 60-minute inactivity timeouts.
- **Thread-Local Audit Logging**: Every mutating database transaction logs the actor username, client IP address, timestamp, affected model, and before/after JSON diff in `apps.audit.models.AuditLog`.
