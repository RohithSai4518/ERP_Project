# Nexus ERP - Complete Database Entity-Relationship (ER) Architecture Diagrams

This document contains comprehensive visual ER diagrams modeling table structures, primary keys, foreign keys, cardinality relationships, and data dependencies across all 22 modules of Nexus ERP.

---

## 1. Human Capital & Workforce Management (HRM)

```mermaid
erDiagram
    COMPANY ||--o{ BRANCH : "operates across"
    COMPANY ||--o{ DEPARTMENT : "structures"
    DEPARTMENT ||--o{ JOB_POSITION : "contains"
    
    BRANCH ||--o{ EMPLOYEE : "stations"
    DEPARTMENT ||--o{ EMPLOYEE : "assigns"
    JOB_POSITION ||--o{ EMPLOYEE : "classifies"
    EMPLOYEE ||--o{ EMPLOYEE : "manages (recursive)"

    EMPLOYEE ||--o{ ATTENDANCE_RECORD : "punches"
    SHIFT ||--o{ ATTENDANCE_RECORD : "schedules"

    EMPLOYEE ||--o{ LEAVE_ALLOCATION : "holds"
    LEAVE_TYPE ||--o{ LEAVE_ALLOCATION : "categorizes"
    EMPLOYEE ||--o{ LEAVE_REQUEST : "submits"
    LEAVE_TYPE ||--o{ LEAVE_REQUEST : "specifies"

    COMPANY ||--o{ PAYROLL_PERIOD : "schedules"
    PAYROLL_PERIOD ||--o{ PAYSLIP : "contains"
    EMPLOYEE ||--o{ PAYSLIP : "receives"
    SALARY_STRUCTURE ||--o{ SALARY_COMPONENT : "aggregates"
```

---

## 2. Supply Chain, Inventory & Procure-to-Pay (P2P)

```mermaid
erDiagram
    PRODUCT_CATEGORY ||--o{ PRODUCT : "groups"
    UNIT_OF_MEASURE ||--o{ PRODUCT : "measures"
    PRODUCT ||--o{ PRODUCT_TIER_PRICING : "discounts"

    COMPANY ||--o{ WAREHOUSE : "owns"
    BRANCH ||--o{ WAREHOUSE : "houses"
    WAREHOUSE ||--o{ STORAGE_LOCATION : "organizes"

    WAREHOUSE ||--o{ STOCK_LEVEL : "stores"
    PRODUCT ||--o{ STOCK_LEVEL : "quantifies"
    STOCK_LEVEL ||--o{ STOCK_VALUATION_LAYER : "maintains FIFO"

    SUPPLIER_CATEGORY ||--o{ SUPPLIER : "classifies"
    SUPPLIER ||--o{ PURCHASE_ORDER : "receives"
    WAREHOUSE ||--o{ PURCHASE_ORDER : "delivers to"
    PURCHASE_ORDER ||--o{ PURCHASE_ORDER_ITEM : "itemizes"
    PRODUCT ||--o{ PURCHASE_ORDER_ITEM : "specifies"

    PURCHASE_ORDER ||--o{ GOODS_RECEIPT_NOTE : "fulfills"
    GOODS_RECEIPT_NOTE ||--o{ GOODS_RECEIPT_ITEM : "inspects"

    PURCHASE_ORDER ||--o{ VENDOR_BILL : "3-way matches"
    GOODS_RECEIPT_NOTE ||--o{ VENDOR_BILL : "verifies"
```

---

## 3. Commercial Sales & Order-to-Cash (O2C)

```mermaid
erDiagram
    CUSTOMER_CATEGORY ||--o{ CUSTOMER : "classifies"
    CUSTOMER ||--o{ SALES_QUOTATION : "requests"
    SALES_QUOTATION ||--o{ SALES_ORDER : "converts to"
    CUSTOMER ||--o{ SALES_ORDER : "places"
    WAREHOUSE ||--o{ SALES_ORDER : "dispatches from"

    SALES_ORDER ||--o{ SALES_ORDER_ITEM : "itemizes"
    PRODUCT ||--o{ SALES_ORDER_ITEM : "orders"
    TAX_RATE ||--o{ SALES_ORDER_ITEM : "taxes"

    SALES_ORDER ||--o{ CUSTOMER_INVOICE : "generates"
    CUSTOMER_INVOICE ||--o{ INVOICE_ITEM : "bills"
    CUSTOMER_INVOICE ||--o{ PAYMENT_RECEIPT : "settles"
```

---

## 4. General Ledger, Banking & Asset Accounting

```mermaid
erDiagram
    COMPANY ||--o{ ACCOUNT : "establishes COA"
    CURRENCY ||--o{ ACCOUNT : "denominates"
    
    COMPANY ||--o{ JOURNAL_ENTRY : "records"
    JOURNAL_ENTRY ||--o{ JOURNAL_ENTRY_LINE : "balances Dr/Cr"
    ACCOUNT ||--o{ JOURNAL_ENTRY_LINE : "posts to"

    ACCOUNT ||--o{ BANK_ACCOUNT : "links GL cash"
    BANK_ACCOUNT ||--o{ BANK_TRANSACTION : "clears"

    ASSET_CATEGORY ||--o{ ASSET : "depreciates"
    ASSET ||--o{ ASSET_ASSIGNMENT : "custody transfers"
    ASSET ||--o{ ASSET_MAINTENANCE : "service repairs"
    EMPLOYEE ||--o{ ASSET_ASSIGNMENT : "holds equipment"
```

---

## 5. Operations, Projects, Support & Audit

```mermaid
erDiagram
    PROJECT_CATEGORY ||--o{ PROJECT : "groups"
    PROJECT ||--o{ TASK : "breaks down"
    TASK ||--o{ TIMESHEET : "logs labor hours"
    EMPLOYEE ||--o{ TIMESHEET : "records"

    EMPLOYEE ||--o{ EXPENSE_CLAIM : "submits"
    EXPENSE_CATEGORY ||--o{ EXPENSE_ITEM : "classifies"
    EXPENSE_CLAIM ||--o{ EXPENSE_ITEM : "itemizes"

    CUSTOMER ||--o{ SUPPORT_TICKET : "opens"
    TICKET_CATEGORY ||--o{ SUPPORT_TICKET : "classifies"
    SUPPORT_TICKET ||--o{ TICKET_MESSAGE : "threads"

    USER ||--o{ AUDIT_LOG : "triggers mutation"
    USER ||--o{ NOTIFICATION : "receives"
```
