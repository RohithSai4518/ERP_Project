# Nexus ERP - Human Capital & Payroll Operations Manual

This comprehensive user manual covers operational procedures, data flows, validation rules, and compliance workflows for HR, Staff Management, Attendance, Leave Management, and Payroll.

---

## Chapter 1: Staff Onboarding & Organizational Hierarchy

### 1.1. Creating a New Employee Profile
1. Navigate to **HR & Personnel &rarr; Employee Directory &rarr; + Add Employee**.
2. Complete the required personal identification fields:
   - **Employee Badge Number**: Must be globally unique across all branches (e.g. `EMP-045`).
   - **First & Last Name**: Official legal names matching government identity documents.
   - **Corporate Email**: Domain email for platform authentication and notification delivery.
3. Assign organizational coordinates:
   - **Branch**: Physical operating office where the employee is stationed.
   - **Department**: Functional unit (e.g. Engineering, Sales, Finance).
   - **Job Position**: Determines standard job title, band level, and baseline salary range.
   - **Direct Manager**: Select supervisor to construct the interactive organizational hierarchy tree.
4. Set compensation & contract terms:
   - **Annual Base Salary**: Numerical dollar amount (e.g. `$120,000.00`).
   - **Employment Type**: Full-Time, Part-Time, Contractor, or Intern.
   - **Hire Date**: Effective start date of employment contract.
5. Click **Save Employee Profile**. The system automatically creates a linked user account with appropriate default role permissions.

### 1.2. Emergency Contacts & Qualifications
- **Emergency Contacts**: Store Next-of-Kin contact records, relationship, and 24/7 telephone numbers.
- **Qualifications**: Record university degrees, certifications, licenses, and graduation years for HR compliance audits.

---

## Chapter 2: Shift Scheduling & Time Tracking

### 2.1. Work Shift Management
Shifts dictate work expectation boundaries and grace periods:
- **Standard Corporate Day Shift**: 9:00 AM to 5:00 PM (15-minute grace period, 60-minute unpaid lunch break).
- **Logistics Early Shift**: 7:00 AM to 3:30 PM (10-minute grace period, 30-minute break).
- **Night Shift**: Spans midnight boundary with automatic date indexing.

### 2.2. Daily Punch Clock & Kiosk Operations
Employees record daily attendance via the web portal or designated warehouse kiosks:
1. **Check-In Punch**: Recorded upon arrival. If the punch occurs past `Shift.start_time + Shift.grace_period_minutes`, the system automatically flags `is_late=True` and records the exact `late_minutes`.
2. **Check-Out Punch**: Recorded upon shift departure. The system computes:
   $$\text{Total Hours} = \text{CheckOut Time} - \text{CheckIn Time} - \text{Break Duration}$$
   $$\text{Regular Hours} = \min(\text{Total Hours}, 8.00)$$
   $$\text{Overtime Hours} = \max(0.00, \text{Total Hours} - 8.00)$$
3. **Daily Attendance Register**: Supervisors review real-time presence grids, approve manual punch adjustments, and resolve missing check-out anomalies.

---

## Chapter 3: Leave Management & Holiday Calendars

### 3.1. Leave Types & Entitlement Policies
- **Paid Annual Vacation Leave (`LT-ANNUAL`)**: Standard 20 paid days allocated at the beginning of each calendar year.
- **Paid Medical & Sick Leave (`LT-SICK`)**: 10 paid days dedicated for health recuperation.
- **Maternity / Paternity Leave**: Extended parental leave allocations.
- **Unpaid Leave of Absence**: Zero compensation leave preserving employee seniority.

### 3.2. Leave Request & Approval Flow
1. **Submission**: Employee selects leave type, start date, end date, and reason.
2. **Working-Day Calculator**: The system automatically computes working days by excluding Saturdays, Sundays, and official `PublicHoliday` calendar records.
3. **Balance Validation**: The system checks `LeaveAllocation.remaining_days >= requested_days`. If insufficient balance exists, submission is blocked with an informative validation error.
4. **Managerial Approval**: Direct manager receives a notification and reviews the pending request.
5. **Deduction Commit**: Upon approval, `LeaveAllocation.used_days` is incremented and a confirmation alert is dispatched to the employee.

---

## Chapter 4: Progressive Payroll Batch Processing

### 4.1. Monthly Payroll Wizard Workflow
Payroll processing is conducted in controlled monthly batches:
1. Navigate to **Payroll &rarr; Payroll Periods &rarr; Select Draft Period**.
2. Click **⚡ Process Batch**. The `PayrollService` executes the calculation pipeline for every active employee:
   - Derives monthly basic salary: $\text{Basic} = \text{Annual Salary} / 12$.
   - Calculates living & housing allowances: $\text{HRA} = \text{Basic} \times 15\%$.
   - Computes attendance absence penalties if unapproved unpaid absences exist.
   - Evaluates progressive income tax withholdings using marginal federal tax brackets.
   - Evaluates statutory FICA employee deductions (6.2% Social Security up to wage cap, 1.45% Medicare, +0.9% high-earner surtax).
   - Generates an immutable, printable `Payslip` record.
3. Review batch summary totals: Total Gross Earnings, Total Statutory Withholdings, Total Net Disbursed.
4. Click **Close & Disburse**. The system posts a balanced Journal Entry to the General Ledger:
   - **Debit**: Salaries & Benefits Expense (`6010`)
   - **Credit**: Taxes Withholding Payable (`2110`)
   - **Credit**: Operating Bank Account (`1020`)

### 4.2. NACHA Direct Deposit File Generation
1. Inside the closed payroll period, click **Export NACHA ACH File**.
2. The system generates an official 94-character fixed-width text file formatted according to US NACHA rules.
3. Upload the resulting ACH batch file directly to corporate banking portals (e.g. JPMorgan Chase Access, SVB Treasury) for automated electronic salary direct deposit.
