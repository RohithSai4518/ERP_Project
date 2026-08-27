# Technical Specification: Multi-Warehouse Inventory & FIFO Valuation (App 09)

## 1. Module Overview
The Inventory subsystem (`apps.inventory`) tracks physical stock across distribution hubs, manages inter-warehouse transfers, enforces strict FIFO / FEFO valuation layer accounting, calculates Economic Order Quantity (EOQ), and generates ABC cycle counting queues.

---

## 2. Data Models & Entity Schemas

### 2.1. `Warehouse` & `StorageLocation`
- `warehouse_code`, `name` (CharField): Facility master details.
- `StorageLocation`: Aisle, rack, shelf, and bin coordinates for directed putaway.

### 2.2. `StockLevel`
- `quantity_on_hand` (DecimalField): Total physical units inside facility.
- `quantity_reserved` (DecimalField): Committed to open sales orders.
- `quantity_available` (Calculated Property): `quantity_on_hand - quantity_reserved`.
- `reorder_point`, `reorder_quantity` (DecimalField): Replenishment thresholds.

### 2.3. `StockValuationLayer`
- `batch_number` (CharField, Indexed): Batch / Lot traceability ID.
- `initial_quantity`, `remaining_quantity` (DecimalField).
- `unit_cost` (DecimalField): Exact landed purchase cost.
- `received_at` (DateTimeField): Queue ordering index for FIFO consumption.
- `expiration_date` (DateField): Shelf-life expiry index for FEFO rotation.

---

## 3. Mathematical & Algorithmic Engines

### 3.1. Wilson Economic Order Quantity (EOQ)
$$\text{EOQ} = \sqrt{\frac{2 \cdot D \cdot S}{H}}$$
- $D$ = Annual Demand Units, $S$ = Setup / Purchase Order Cost, $H$ = Holding Cost per unit per year.

### 3.2. Statistical Reorder Point (ROP) with Safety Stock
$$\text{Safety Stock} = Z \cdot \sigma_d \cdot \sqrt{L}$$
$$\text{ROP} = (d \cdot L) + \text{Safety Stock}$$
- $d$ = Daily Demand, $L$ = Supplier Lead Time in days, $Z$ = Service level normal distribution factor.
