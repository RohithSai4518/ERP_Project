# Standard Operating Procedure (SOP-10): Enterprise Security Incident Response & Audit Forensics

## 1. Purpose & Scope
This SOP defines the rapid response protocols, forensic audit log extraction, account isolation, and regulatory disclosure workflows for enterprise cybersecurity incidents and unauthorized access attempts.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Incident Detection & Identification
1. Monitor real-time security alerts:
   - Multiple failed login attempts triggering account lockout.
   - Segregation of Duties (SoD) toxic permission assignments.
   - API rate limit DDoS spikes.

### Step 2: Immediate Containment & Account Isolation
1. If an account is compromised:
   - In Nexus ERP, navigate to **Identity & Access &rarr; Users &rarr; Select Compromised User**.
   - Toggle **`is_active = False`** and **`is_locked_out = True`**.
   - Terminate active session tokens and invalidate 2FA shared secrets.

### Step 3: Forensic Audit Trail Extraction
1. Navigate to **Audit & Compliance &rarr; Audit Logs**.
2. Filter logs by the target user ID and IP address range across the incident timeline.
3. Export complete cryptographic JSON audit diff package containing all mutations committed by the account.

### Step 4: Post-Incident Eradication & Remediation
1. Rotate API secrets and database master passwords.
2. Review General Ledger postings committed during the breach window; execute correcting reversal vouchers if unauthorized transactions exist.
3. Prepare formal SOC-2 / GDPR incident report within 72 hours.
