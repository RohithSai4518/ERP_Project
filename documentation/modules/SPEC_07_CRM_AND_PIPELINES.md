# Technical Specification: Customer Relationship Management (CRM) & Pipelines (App 07)

## 1. Module Overview
The CRM subsystem (`apps.crm`) manages prospective inbound leads, predictive multi-factor BANT lead scoring, multi-stage sales opportunity pipelines, enterprise customer profiles, and customer journey RFM segmentation.

---

## 2. Data Models & Entity Schemas

### 2.1. `Lead`
- `company_name`, `job_title`, `email`, `phone` (CharField).
- `estimated_value` (DecimalField): Projected deal volume.
- `score` (IntegerField): Automated BANT predictive score (0 to 100).
- `status`: `new`, `contacted`, `qualified`, `unqualified`, `converted`.

### 2.2. `Customer`
- `customer_code` (CharField, Unique): Customer master ID (e.g. `CUST-1001`).
- `name`, `tax_id` (CharField).
- `credit_limit` (DecimalField): Maximum allowable open AR balance.
- `payment_terms_days` (IntegerField): Credit payment term window (e.g. 30, 45, 60 days).

### 2.3. `Opportunity`
- `stage`: `discovery`, `proposal`, `negotiation`, `won`, `lost`.
- `probability_percent` (IntegerField): Stage-weighted closure probability.
- `expected_revenue` (DecimalField): $\text{Expected Revenue} = \text{Deal Value} \times \text{Probability}$.

---

## 3. Algorithmic Scoring & Territory Routing
- **Lead Scoring Engine**: Evaluates domain validity (+15), executive job titles (+15), deal volume $\ge \$50k$ (+30), and referral source (+20).
- **Territory Routing**: Routes inbound prospects to designated regional Account Executives based on state jurisdiction and industry vertical.
