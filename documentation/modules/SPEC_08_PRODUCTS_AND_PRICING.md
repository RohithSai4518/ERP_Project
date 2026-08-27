# Technical Specification: Product Master Catalog & Dynamic Pricing (App 08)

## 1. Module Overview
The Products subsystem (`apps.products`) establishes the master merchandise, component, and service catalog, hierarchical categories, Units of Measure (UOM), volume tier price schedules, and EAN-13 barcode generation.

---

## 2. Data Models & Entity Schemas

### 2.1. `Product`
- `sku` (CharField, Unique, Indexed): Master Stock Keeping Unit code.
- `name`, `brand` (CharField).
- `category` (ForeignKey): Hierarchical product category.
- `uom` (ForeignKey): Standard unit of measure (Each, Box, Kilogram, License).
- `cost_price` (DecimalField): Baseline standard acquisition cost.
- `selling_price` (DecimalField): MSRP / standard catalog retail price.
- `barcode` (CharField, Indexed): EAN-13 / GS1 symbology string.

### 2.2. `ProductTierPricing`
- `min_quantity` (DecimalField): Volume threshold (e.g. 10+ units).
- `unit_price` (DecimalField): Discounted volume price.

---

## 3. Algorithmic Engines

### 3.1. EAN-13 Modulo-10 Checksum Calculation
$$\text{Sum} = \sum_{i=1}^{12} d_i \times (1 \text{ if } i \text{ is odd else } 3)$$
$$\text{Check Digit} = (10 - (\text{Sum} \pmod{10})) \pmod{10}$$

### 3.2. Margin Guardrails
The `DynamicPricingEngine` calculates:
$$\text{Gross Margin \%} = \frac{\text{Selling Price} - \text{Cost Price}}{\text{Selling Price}} \times 100$$
If gross margin $< 15\%$, the transaction triggers a managerial review alert.
