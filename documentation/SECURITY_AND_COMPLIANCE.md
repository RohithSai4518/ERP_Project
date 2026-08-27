# Nexus ERP - Security Architecture & Regulatory Compliance Manual

## 1. Executive Security Posture

Nexus ERP is architected to satisfy the stringent compliance requirements of enterprise security frameworks including **SOC-2 Type II**, **Sarbanes-Oxley Act (SOX) Section 404**, **ISO/IEC 27001:2022**, and **GDPR / CCPA** data privacy mandates.

```
+-----------------------------------------------------------------------------------+
|                        DEFENSE-IN-DEPTH SECURITY MATRIX                           |
+-----------------------------------------------------------------------------------+
|                                                                                   |
|  [ LAYER 1: NETWORK & PERIMETER ]                                                 |
|  * TLS 1.3 / Perfect Forward Secrecy (PFS)                                        |
|  * IP Geofencing & CIDR Whitelisting for Administrative Endpoints                |
|  * Token Bucket Dynamic Rate Limiting & DDoS Shield                               |
|                                                                                   |
|  [ LAYER 2: IDENTITY & ACCESS MANAGEMENT (IAM) ]                                  |
|  * Argon2id / PBKDF2 Password Hashing (390,000 Iterations)                        |
|  * RFC 6238 Time-Based One-Time Password (TOTP) 2FA                               |
|  * Automated Account Lockout (5 Failed Attempts / 15-Minute Cooldown)             |
|  * Strict Role-Based Access Control (RBAC) & Segregation of Duties (SoD)          |
|                                                                                   |
|  [ LAYER 3: APPLICATION & TRANSACTION INTEGRITY ]                                 |
|  * Parameterized SQL Queries & ORM Object Escaping (Zero Raw SQL Injections)      |
|  * Context-Aware HTML Auto-Escaping & CSP Headers (Zero XSS)                     |
|  * SameSite=Lax + Secure + HTTP-Only Session & CSRF Protection Tokens             |
|  * Pessimistic Database Row Locking (`select_for_update`) for Sequence Generators  |
|                                                                                   |
|  [ LAYER 4: AUDIT TRAIL & NON-REPUDIATION ]                                      |
|  * Immutable Thread-Local Audit Middleware Recording Every DB Mutation           |
|  * Before/After JSON Attribute Diffs with Actor IP & Timestamp                    |
|  * HMAC-SHA256 Cryptographically Signed Outbound Webhooks                         |
|                                                                                   |
+-----------------------------------------------------------------------------------+
```

---

## 2. Sarbanes-Oxley (SOX) 404 Internal Controls

### 2.1. Segregation of Duties (SoD) Enforcement
Under SOX Section 404, no single corporate user may possess end-to-end authorization to commit enterprise funds and conceal errors. The `ComplianceAuditReporter` automatically scans role grants to detect toxic combinations:

1. **Purchasing vs. Disbursement**:
   - `PURCHASING_BUYER` (can create POs) CANNOT hold `ACCOUNTS_PAYABLE_CLERK` (can approve vendor bills and wire releases).
2. **Sales vs. Credit Risk**:
   - `SALES_REP` (can negotiate deal terms) CANNOT hold `CREDIT_CONTROLLER` (can override customer credit limits).
3. **Payroll Calculation vs. Treasury Authorization**:
   - `PAYROLL_CLERK` (can input salary bonuses) CANNOT hold `BANK_SIGNATORY` (can approve NACHA ACH disbursement files).

### 2.2. Immutable General Ledger Invariant
- Once a `JournalEntry` is flagged `is_posted=True`, database row updates to amounts or accounts are strictly forbidden.
- Adjustments must be executed via distinct, numbered **Reversal / Correcting Journal Vouchers**, preserving complete audit non-repudiation.

---

## 3. Cryptographic Standards & Key Management

### 3.1. Password Hashing
- Master authentication credentials utilize Django's `PBKDF2PasswordHasher` with SHA-256 and **390,000 hashing rounds**, or Argon2id memory-hard algorithms.
- Passwords must meet enterprise complexity standards: Minimum 12 characters, requiring uppercase, lowercase, numeric digits, and special symbols.

### 3.2. Outbound Webhook HMAC Signatures
All asynchronous notifications dispatched to third-party webhooks include an HMAC-SHA256 signature calculated over the raw JSON payload using a per-tenant 256-bit secret key, mitigating man-in-the-middle tampering.

---

## 4. GDPR & CCPA Data Privacy Governance

### 4.1. Right to Erasure (Data Anonymization)
Upon receipt of a formal GDPR Article 17 "Right to be Forgotten" request:
- Financial ledger lines, tax invoices, and payslips must be retained for 7 years to satisfy statutory tax laws.
- Personal Identifiable Information (PII) on the `User` and `Employee` record (first name, last name, email, direct phone, home address) is anonymized with cryptographic pseudonyms (`DELETED_USER_<UUID>`).

### 4.2. Access Logs & Exportability
Employees and customers can request a complete, machine-readable JSON archive of all personal data held within the ERP system within 30 business days via the self-service export engine.
