# Technical Specification: Project Sprints & Earned Value Management (EVM) (App 13)

## 1. Module Overview
The Projects subsystem (`apps.projects`) manages client implementations, engineering initiatives, interactive sprint Kanban boards, employee timesheet logging, Critical Path Method (CPM) scheduling, and quantitative Earned Value Management (EVM) health metrics.

---

## 2. Data Models & Entity Schemas

### 2.1. `Project`
- `project_code` (CharField, Unique): Project ID (e.g. `PRJ-2026-001`).
- `name` (CharField): Deliverable title.
- `project_manager` (ForeignKey): Assigned lead.
- `budget` (DecimalField): Budget at Completion (BAC).
- `actual_cost` (DecimalField): Cumulative labor & expense spend.
- `progress_percent` (IntegerField): Overall scope completion (0 to 100).
- `status`: `planning`, `in_progress`, `on_hold`, `completed`, `cancelled`.

### 2.2. `Task` & `Timesheet`
- `task_code` (CharField): Task identifier.
- `status`: `todo`, `in_progress`, `review`, `done`.
- `estimated_hours`, `actual_hours` (DecimalField).
- `Timesheet`: Hourly labor logs capturing employee, task, date, hours, and billable rate.

---

## 3. Mathematical & Algorithmic Engines

### 3.1. Earned Value Management (EVM) Formulae
- **Budget at Completion (BAC)**: Approved project baseline budget.
- **Earned Value (EV)**: $\text{EV} = \text{BAC} \times \frac{\text{Progress \%}}{100}$.
- **Cost Variance (CV)**: $\text{CV} = \text{EV} - \text{AC}$.
- **Schedule Variance (SV)**: $\text{SV} = \text{EV} - \text{PV}$.
- **Cost Performance Index (CPI)**: $\text{CPI} = \frac{\text{EV}}{\text{AC}}$.
- **Schedule Performance Index (SPI)**: $\text{SPI} = \frac{\text{EV}}{\text{PV}}$.
- **Estimate at Completion (EAC)**: $\text{EAC} = \frac{\text{BAC}}{\text{CPI}}$.

### 3.2. Critical Path Method (CPM) Forward/Backward Passes
Computes task Early Start, Early Finish, Late Start, Late Finish, and identifies zero-slack tasks on the Critical Path.
