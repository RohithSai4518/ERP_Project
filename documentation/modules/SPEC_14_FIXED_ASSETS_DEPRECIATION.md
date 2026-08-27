# Technical Specification: Capital Fixed Assets & Depreciation (App 14)

## 1. Module Overview
The Assets subsystem (`apps.assets`) maintains physical capital equipment records, barcode asset tags, employee custody tracking, preventive maintenance logs, IAS 36 asset impairment testing, and multi-method depreciation schedules (Straight-Line & Double-Declining Balance).

---

## 2. Data Models & Entity Schemas

### 2.1. `AssetCategory` & `Asset`
- `asset_code` (CharField, Unique): Asset barcode tag (e.g. `AST-00101`).
- `name`, `serial_number` (CharField).
- `purchase_date` (DateField), `purchase_cost` (DecimalField).
- `salvage_value` (DecimalField): Estimated residual value.
- `useful_life_years` (IntegerField).
- `current_book_value` (DecimalField): Carrying balance sheet value.
- `status`: `in_storage`, `assigned`, `maintenance`, `disposed`, `written_off`.

### 2.2. `AssetAssignment` & `AssetMaintenance`
- `AssetAssignment`: Custody handovers between warehouse depots and employees.
- `AssetMaintenance`: Service repairs, certified vendors, and maintenance expense amounts.

---

## 3. Mathematical & Algorithmic Engines

### 3.1. Straight-Line Depreciation Formula
$$\text{Annual Depreciation} = \frac{\text{Purchase Cost} - \text{Salvage Value}}{\text{Useful Life in Years}}$$
$$\text{Monthly Depreciation} = \frac{\text{Annual Depreciation}}{12}$$

### 3.2. IAS 36 Impairment Testing & Disposal Valuation
$$\text{Impairment Loss} = \max(0.00, \text{Carrying Book Value} - \text{Recoverable Fair Value})$$
$$\text{Disposal Capital Gain / (Loss)} = \text{Net Sale Proceeds} - \text{Carrying Book Value}$$
