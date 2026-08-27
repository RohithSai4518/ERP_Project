# Technical Specification: Executive Dashboards & KPI Cockpits (App 18)

## 1. Module Overview
The Dashboards subsystem (`apps.dashboards`) aggregates real-time Key Performance Indicators (KPIs) across all 22 ERP modules, rendering dynamic SVG chart widgets, financial trends, operational health metrics, and quick-action navigation bars.

---

## 2. KPI Metrics & Aggregations

### 2.1. Financial & Commercial KPIs
- **Monthly Gross Revenue**: Aggregate total of confirmed sales invoices.
- **Gross Profit Margin %**: Real-time revenue less recognized FIFO COGS.
- **Open AR Exposure**: Unpaid customer balances past due.
- **Monthly Payroll Burn**: Total monthly disbursed gross salaries.

### 2.2. Operational & Workforce KPIs
- **Active Headcount**: Total active staff across all operating branches.
- **Today's Attendance Rate**: Percent of scheduled employees present.
- **Warehouse Inventory Valuation**: Total asset value of unconsumed FIFO stock layers.
- **Open Support Escalations**: Tickets in critical or breached SLA health states.

---

## 3. UI Visualization Engine
- Utilizes pure CSS Grid design tokens and zero-dependency SVG vector charting components (`static/js/erp_charts.js`) with zero third-party chart library dependencies.
