# Nexus ERP - Developer Guidelines & Contributing Code

## 1. Project Standards & Architecture Invariants

Thank you for contributing to Nexus ERP. To maintain enterprise-grade software standards across all 22 modules, all pull requests and code modifications must strictly obey the following core architectural invariants:

---

## 2. Mandatory Rules

### 2.1. Strict Permissive License Policy
- **Zero GPL**: Do not include GPLv2, GPLv3, AGPL, or LGPL licensed dependencies or code snippets.
- **Zero Apache**: Do not include Apache-2.0 licensed libraries or code snippets.
- **Permissive Foundation**: All code and third-party dependencies must be strictly MIT, BSD, ISC, PSF, or HPND.
- Verify compliance prior to submission: `python scripts/check_licenses.py`.

### 2.2. General Ledger Immutability & Double-Entry Equality
- Every financial mutation must balance: $\sum \text{Debit} = \sum \text{Credit} > 0$.
- Never directly modify or delete posted `JournalEntry` rows. Adjustments must be executed via correcting reversal journal vouchers.

### 2.3. FIFO Stock Layer Queues
- Inventory depletion must always consume from `StockValuationLayer` in strict chronological order based on `received_at ASC` where `remaining_quantity > 0`.

### 2.4. Zero N+1 Database Query Policy
- Always utilize `select_related()` for foreign keys and `prefetch_related()` for reverse relations in Django view queries.

---

## 3. Development Workflow & Running Test Suites

```bash
# 1. Activate virtual environment
source venv/bin/activate  # or venv\Scripts\activate on Windows

# 2. Run schema migrations
python manage.py makemigrations
python manage.py migrate

# 3. Populate enterprise seed data
python manage.py seed_erp

# 4. Execute the comprehensive unit test suite
python manage.py test

# 5. Run license compliance gatekeeper
python scripts/check_licenses.py

# 6. Audit Lines of Code (LOC)
python scripts/count_loc.py
```
