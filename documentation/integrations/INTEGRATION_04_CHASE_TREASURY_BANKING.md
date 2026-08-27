# Integration Specification: Tier-1 Treasury Banking (JPMorgan Chase Access)

## 1. Executive Summary
This document specifies the direct host-to-host (H2H) SFTP and API integration with JPMorgan Chase Treasury Services for automated payroll ACH disbursements, vendor wires, and intraday BAI2/MT940 statement feeds.

---

## 2. Secure Transport & Protocols
- **Transport**: Mutual TLS (mTLS) with client x509 certificates + SSH Key Authentication on Port 22.
- **Outbound Directory**: `/outgoing/ach/` (94-column NACHA files from `apps.payroll.direct_deposit_nacha`).
- **Inbound Directory**: `/incoming/statements/` (Intraday and End-of-Day BAI2 / SWIFT MT940 statement feeds).

---

## 3. Automated Ingestion Cron Schedule
- A background worker polls `/incoming/statements/` every 60 minutes.
- Parses statement lines into `apps.accounting.bank_reconciliation` for automatic matching.
