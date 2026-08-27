# Technical Specification: Human Resources, Staff & Compensation (App 03)

## 1. Module Overview
The Employees subsystem (`apps.employees`) maintains master personnel records, salary compensation grades, organizational reporting lines, emergency contacts, and professional qualification histories.

---

## 2. Data Models & Entity Schemas

### 2.1. `Employee`
- `employee_number` (CharField, Unique): Corporate employee badge ID (e.g. `EMP-001`).
- `user` (OneToOneField): Linked user platform account.
- `branch`, `department`, `job_position` (ForeignKey): Organizational hierarchy coordinates.
- `manager` (ForeignKey, Self-Referential): Direct supervisor.
- `salary` (DecimalField): Annual base gross salary.
- `employment_type` (CharField): Full-Time, Part-Time, Contractor, Intern.
- `status` (CharField): Active, On-Leave, Terminated.

### 2.2. `JobPosition`
- `code` (CharField, Unique): Position code (e.g. `POS-DEV-SR`).
- `title` (CharField): Job title.
- `min_salary`, `max_salary` (DecimalField): Salary band guardrails.

---

## 3. Business Workflows & Invariants
- **Supervisor Tree Integrity**: Prevents circular management loops (e.g., A reports to B, B reports to A).
- **Automated Account Provisioning**: Creating an employee automatically creates an active user account with Self-Service permissions.
