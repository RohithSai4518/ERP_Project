# Standard Operating Procedure (SOP-01): New Employee Staff Onboarding

## 1. Purpose & Scope
This Standard Operating Procedure defines the mandatory steps required to onboard new corporate personnel into Nexus ERP, establishing identity records, compensation structures, shift assignments, and Role-Based Access Control (RBAC) credentials.

---

## 2. Step-by-Step Execution Workflow

### Step 1: Human Resources Candidate Verification
1. Verify signed offer letter, government identity documents (Passport, Driver's License), and statutory tax declaration forms (W-4 / I-9).
2. Assign official corporate **Employee Badge Number** (e.g. `EMP-045`).

### Step 2: Employee Profile Creation in Nexus ERP
1. Navigate to **HR & Personnel &rarr; Employee Directory &rarr; + Add Employee**.
2. Input employee legal name, corporate email address, and direct telephone contact.
3. Assign organizational coordinates:
   - **Branch**: Operating corporate office.
   - **Department**: Organizational business unit.
   - **Job Position**: Sets standard salary band boundaries.
   - **Direct Manager**: Select supervisor to populate the organizational hierarchy tree.
4. Input compensation details: Annual Gross Salary (e.g. `$135,000.00`).
5. Click **Save Employee Profile**.

### Step 3: Shift Assignment & Leave Allocation
1. Navigate to **Attendance & Shifts &rarr; Shift Assignments**.
2. Assign the standard working shift (e.g. `Day Shift 9:00 AM - 5:00 PM`).
3. Navigate to **Leave Management &rarr; Leave Allocations**.
4. Generate standard annual allocations (20 Paid Vacation Days, 10 Paid Sick Days).

### Step 4: Access Credential Dispatch
1. The employee receives an automated activation email containing their login handle and temporary credential.
2. Upon first login, the employee is required to configure **RFC 6238 TOTP Two-Factor Authentication (2FA)** and store emergency backup recovery codes.
