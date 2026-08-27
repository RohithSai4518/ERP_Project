# Standard Operating Procedure (SOP-08): Customer Helpdesk Incident Triage & SLA Resolution

## 1. Purpose & Scope
This SOP defines the triage protocol for incoming customer hardware, software, and billing support tickets, SLA timer monitoring, escalation tiers, and customer issue resolution.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Ticket Ingestion & Priority Classification
1. Incoming tickets are assigned a priority level based on business impact:
   - **Urgent / P1 (4-Hour SLA)**: Complete system outage or critical hardware failure.
   - **High / P2 (8-Hour SLA)**: Major functional impairment with workaround available.
   - **Medium / P3 (24-Hour SLA)**: Standard technical question or configuration assistance.
   - **Low / P4 (48-Hour SLA)**: Cosmetic bug or feature inquiry.

### Step 2: SLA Timer Computation
1. The `ServiceLevelAgreementEngine` computes target resolution deadline advancing only through active business hours (8:00 AM - 6:00 PM, Mon-Fri).

### Step 3: Investigation & Knowledge Base Search
1. Support engineer uses the automated **Knowledge Base Recommendation Widget** to locate relevant technical resolution runbooks.
2. Engineer posts public updates to the customer or internal private notes to collaborate with engineering.

### Step 4: Resolution & Ticket Closure
1. Once resolved, engineer inputs root cause and solution summary.
2. Click **✓ Resolve Ticket**.
3. The system dispatches a satisfaction survey to the customer and records SLA compliance metrics.
