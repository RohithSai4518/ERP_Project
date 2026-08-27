# Technical Specification: Multi-Company Organization & Branch Structure (App 02)

## 1. Module Overview
The Organization subsystem (`apps.organization`) manages legal corporate entities, multi-branch geographic networks, functional departments in recursive trees, currencies, and statutory tax rates.

---

## 2. Data Models & Entity Schemas

### 2.1. `Company`
- `legal_name` (CharField): Registered legal entity name.
- `tax_identifier` (CharField): Corporate EIN / VAT / GST identification.
- `base_currency` (ForeignKey): Master functional reporting currency.
- `fiscal_year_start_month` (IntegerField): Default month 1 (January) or customized fiscal cycles.

### 2.2. `Branch`
- `code` (CharField, Unique): Branch code (e.g. `BR-01`).
- `name` (CharField): Office facility or regional distribution hub name.
- `city`, `state`, `country` (CharField): Geographic jurisdiction.
- `is_headquarters` (BooleanField): Flag identifying the enterprise global headquarters.

### 2.3. `Department`
- `parent_department` (ForeignKey, Self-Referential): Recursive tree enabling organizational charts (e.g. R&D &rarr; Software Engineering &rarr; Frontend Team).
- `manager` (ForeignKey): Link to department director employee record.

---

## 3. Multi-Currency Exchange Rate Mechanics
- All financial balances are normalized to the Company `base_currency`.
- Foreign currency transactions record both `amount_currency` and normalized `amount_base = amount_currency * exchange_rate`.
