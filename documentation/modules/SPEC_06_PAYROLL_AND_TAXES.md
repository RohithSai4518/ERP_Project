# Technical Specification: Payroll Processing & Progressive Taxes (App 06)

## 1. Module Overview
The Payroll subsystem (`apps.payroll`) executes monthly compensation batch processing, progressive federal tax withholdings, statutory FICA deductions, overtime wage calculations, 401(k) matching formulas, and NACHA ACH direct deposit generation.

---

## 2. Data Models & Entity Schemas

### 2.1. `SalaryStructure` & `SalaryComponent`
- `component_type`: Basic Salary, Housing Allowance, Transport, Bonus, Deduction, Tax Withholding.
- `calculation_type`: Fixed Flat Amount or Percentage of Basic Salary.

### 2.2. `PayrollPeriod` & `Payslip`
- `start_date`, `end_date`, `payment_date` (DateField): Monthly payroll cycle boundaries.
- `basic_salary`, `gross_salary`, `income_tax`, `deductions_total`, `net_salary` (DecimalField).
- `status`: `draft`, `processed`, `approved`, `paid`.

---

## 3. Mathematical & Algorithmic Engines

### 3.1. Progressive Marginal Income Tax
Marginal federal brackets calculated on annualized gross income less standard allowance deductions:
$$\text{Tax} = \sum_{i=1}^{n} (\text{Bracket Gross}_i \times \text{Rate}_i)$$

### 3.2. NACHA ACH Fixed-Width Direct Deposit Block Structure
Generates 94-column ASCII record files containing:
- Record Type 1: File Header.
- Record Type 5: Company / Batch Header.
- Record Type 6: PPD Entry Detail (Employee routing number, bank account number, net salary dollar amount, employee badge number).
- Record Type 8: Batch Control (Entry count, hash total, total debit/credit debit dollars).
- Record Type 9: File Control Record.
