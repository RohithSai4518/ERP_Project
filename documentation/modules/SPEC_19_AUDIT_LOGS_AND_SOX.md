# Technical Specification: Security Audit Trail & SOX Compliance (App 19)

## 1. Module Overview
The Audit subsystem (`apps.audit`) provides immutable security audit trail logging, thread-local request interception, attribute-level before/after JSON diff calculation, and Segregation of Duties (SoD) conflict analysis for Sarbanes-Oxley (SOX) Section 404 compliance.

---

## 2. Data Models & Entity Schemas

### 2.1. `AuditLog`
- `actor` (ForeignKey): Authenticated user committing mutation.
- `action`: `CREATE`, `UPDATE`, `DELETE`, `LOGIN`, `LOGOUT`, `EXPORT`.
- `target_model` (CharField): E.g. `Product`, `CustomerInvoice`, `Employee`.
- `target_object_id` (CharField): Primary key or business code.
- `object_repr` (CharField): Text representation.
- `changes` (JSONField): Complete key-value delta dictionary (`{"old": ..., "new": ...}`).
- `ip_address`, `user_agent` (GenericIPAddressField / CharField).
- `created_at` (DateTimeField): Immutable timestamp.

---

## 3. Compliance & SoD Engine

### 3.1. Thread-Local Audit Middleware
Captures HTTP request headers, client IP, and authenticated actor in thread-local storage, associating every subsequent database `post_save` or `post_delete` signal with the active request context.

### 3.2. Toxic Role Combination Detection
Scans user permissions to detect incompatible role assignments:
- `PURCHASING_BUYER` + `ACCOUNTS_PAYABLE_CLERK`
- `SALES_REP` + `CREDIT_CONTROLLER`
- `PAYROLL_CLERK` + `BANK_SIGNATORY`
