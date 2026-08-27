# Nexus ERP - Operations, Assets & Support Manual

This manual covers operational workflows for Fixed Capital Assets, Employee Expense Reimbursements, Project Management, Customer Support SLA Resolution, and Audit Compliance.

---

## Chapter 1: Fixed Capital Asset Registry & Depreciation

### 1.1. Registering Capital Assets
1. Navigate to **Assets & Maintenance &rarr; Capital Assets Register &rarr; + Register Asset**.
2. Enter asset identification details:
   - **Asset Tag Code**: Physical barcode label tag (e.g. `AST-TAG-00101`).
   - **Asset Name & Description**: Manufacturer, Model, and Serial Number.
   - **Asset Category**: Determines useful life in years and statutory depreciation method.
3. Enter financial acquisition parameters:
   - **Purchase Date & Acquisition Cost**: Original purchase invoice price.
   - **Estimated Salvage Value**: Expected residual scrap/trade-in value at end of useful life.
4. Click **Register Asset**.

### 1.2. Automated Depreciation Schedule Computation
The system supports multiple GAAP/IFRS depreciation models:
1. **Straight-Line Depreciation**:
   $$\text{Annual Depreciation} = \frac{\text{Purchase Cost} - \text{Salvage Value}}{\text{Useful Life in Years}}$$
2. **Double-Declining Balance Depreciation (DDB)**:
   $$\text{Depreciation Rate} = \frac{2}{\text{Useful Life in Years}}$$
   $$\text{Annual Depreciation} = \text{Beginning Book Value} \times \text{Depreciation Rate}$$

### 1.3. Employee Custody Assignment & Maintenance
- **Assign to Employee**: Transfers physical custody of an asset (e.g. laptop, mobile device, vehicle) to an employee, logging receipt condition.
- **Return to Storage**: Records the return of the asset to the central IT/warehouse depot.
- **Log Maintenance**: Tracks preventive maintenance, repair service costs, and certified vendor technicians.

---

## Chapter 2: Employee Expense Claims & Policy Compliance

### 2.1. Expense Claim Submission
1. Employee navigates to **Expenses & Reimbursements &rarr; 🧾 My Expenses &rarr; + New Expense Claim**.
2. Enter claim title (e.g. "Q3 Client Workshop Seattle") and effective date.
3. Add itemized receipts:
   - Category: Airfare, Hotel Lodging, Meals, Software, or Equipment.
   - Merchant Name, Date, and Amount in dollars.
   - Business Purpose / Description.
4. Click **Submit for Review**.

### 2.2. Policy Enforcement & Managerial Approvals
The `ExpensePolicyValidator` runs automated compliance audits:
- **Per Diem Meal Cap**: Flags any individual meal line exceeding $125.00.
- **Nightly Lodging Cap**: Flags hotel rates exceeding $350.00 / night.
- **High-Value Approvals**: Flags any single receipt $\ge \$1,000.00$ for secondary CFO approval.
5. Approving manager clicks **✓ Approve Claim**.
6. Finance clicks **💵 Disburse Reimbursement**, issuing an electronic ACH credit to the employee's bank account.

---

## Chapter 3: Project Sprints & Earned Value Management (EVM)

### 3.1. Project & Task Sprint Kanban
1. Projects track strategic client implementations and internal R&D initiatives.
2. The project workspace provides an interactive HTML5 drag-and-drop Kanban board:
   - **To Do / Backlog**: Upcoming planned tasks.
   - **In Progress**: Actively worked tasks with logged timesheets.
   - **Under Review / QA**: Deliverables undergoing code review or client acceptance.
   - **Completed / Done**: Finished tasks with accumulated costs.

### 3.2. Earned Value Management (EVM) Health Metrics
The `EarnedValueManagementEngine` computes standardized project metrics:
- **Planned Value (PV)**: Budgeted cost of scheduled work.
- **Earned Value (EV)**: Value of work actually performed: $\text{EV} = \text{Budget} \times \% \text{Progress}$.
- **Actual Cost (AC)**: Total accumulated employee labor cost from timesheets.
- **Schedule Performance Index (SPI)**: $\text{SPI} = \text{EV} / \text{PV}$ ($\text{SPI} \ge 1.0$ is ahead of schedule).
- **Cost Performance Index (CPI)**: $\text{CPI} = \text{EV} / \text{AC}$ ($\text{CPI} \ge 1.0$ is under budget).
- **Estimate at Completion (EAC)**: $\text{EAC} = \text{Budget} / \text{CPI}$.

---

## Chapter 4: Customer Helpdesk & SLA Resolution

### 4.1. Support Ticket Lifecycle
1. Support tickets capture customer hardware faults, billing inquiries, and software requests.
2. Each ticket is assigned a Priority (Low, Medium, High, Urgent/Critical).
3. The `ServiceLevelAgreementEngine` computes an exact resolution deadline by advancing only through operating business hours (8:00 AM to 6:00 PM, Monday through Friday), skipping weekends.
4. Customer support agents post threaded public responses or private internal notes.
5. Upon issue resolution, the agent inputs resolution notes and marks the ticket **✓ Resolved**.

---

## Chapter 5: Security Audit Trail & SOC-2 Compliance

### 5.1. Immutable Audit Logging
- Every create, update, and delete mutation across the ERP ecosystem triggers the `AuditMiddleware`.
- Stores the authenticated actor, client IP address, timestamp, affected model class, object representation, and complete before/after JSON change diffs.
- Audit records are immutable and cannot be deleted or modified through the web interface.

### 5.2. Segregation of Duties (SoD) Conflict Detection
The `ComplianceAuditReporter` automatically inspects role assignments to detect toxic role pairings that violate SOX / SOC-2 internal financial controls:
- Purchasing Buyer + Accounts Payable Clerk.
- Sales Representative + Credit Controller.
- Payroll Clerk + Bank Signatory Wire Approver.
