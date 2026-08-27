# Technical Specification: Leave Management & PTO Accrual (App 05)

## 1. Module Overview
The Leave Management subsystem (`apps.leave_management`) manages annual vacation balances, sick leaves, parental leaves, public holiday calendars, working-day calculations, and monthly tenure-based PTO accruals.

---

## 2. Data Models & Entity Schemas

### 2.1. `LeaveType` & `LeaveAllocation`
- `annual_allowance_days` (DecimalField): Annual baseline entitlement (e.g. 20.0 days).
- `allocated_days`, `used_days` (DecimalField): Real-time balance ledger.
- `remaining_days` (Calculated Property): `allocated_days - used_days`.

### 2.2. `LeaveRequest`
- `start_date`, `end_date` (DateField): Calendar interval.
- `total_days` (DecimalField): Net working days requested (excluding weekends and `PublicHoliday` records).
- `status` (CharField): `pending`, `approved`, `rejected`, `cancelled`.

---

## 3. Business Logic & Accrual Engine
- **Monthly Pro-Rata Accrual**: Monthly rate $= (\text{Base Days} + \text{Tenure Bonus Days}) / 12$.
- **Tenure Bonus Formula**: $+1$ extra PTO day for every 2 full years of completed corporate service.
