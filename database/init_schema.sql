-- =============================================================================
-- NEXUS ERP - MASTER ENTERPRISE DATABASE SCHEMA DEFINITION (DDL)
-- Compliant with PostgreSQL 16+ ACID Transactions & GAAP/IFRS Standards
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. CORE & IDENTITY SUBSYSTEM
-- -----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS core_sequencegenerator (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    prefix VARCHAR(20) NOT NULL,
    suffix VARCHAR(20) DEFAULT '',
    next_number INTEGER NOT NULL DEFAULT 1,
    padding_length INTEGER NOT NULL DEFAULT 4,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_sequence_code ON core_sequencegenerator(code);

CREATE TABLE IF NOT EXISTS accounts_user (
    id BIGSERIAL PRIMARY KEY,
    password VARCHAR(128) NOT NULL,
    last_login TIMESTAMPTZ,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    username VARCHAR(150) NOT NULL UNIQUE,
    first_name VARCHAR(150) DEFAULT '',
    last_name VARCHAR(150) DEFAULT '',
    email VARCHAR(254) NOT NULL UNIQUE,
    phone_number VARCHAR(30) DEFAULT '',
    is_staff BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    failed_login_attempts INTEGER NOT NULL DEFAULT 0,
    is_locked_out BOOLEAN NOT NULL DEFAULT FALSE,
    lockout_until TIMESTAMPTZ,
    last_login_ip INET,
    date_joined TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_user_username ON accounts_user(username);
CREATE INDEX IF NOT EXISTS idx_user_email ON accounts_user(email);

CREATE TABLE IF NOT EXISTS accounts_role (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    code VARCHAR(50) NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    permissions JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_system_role BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS accounts_userrole (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE CASCADE,
    role_id BIGINT NOT NULL REFERENCES accounts_role(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_user_role UNIQUE (user_id, role_id)
);

-- -----------------------------------------------------------------------------
-- 2. ORGANIZATION SUBSYSTEM
-- -----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS organization_currency (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(3) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    symbol VARCHAR(5) NOT NULL,
    exchange_rate_to_base NUMERIC(15, 6) NOT NULL DEFAULT 1.000000,
    is_base BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS organization_company (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE,
    legal_name VARCHAR(250) DEFAULT '',
    tax_identifier VARCHAR(50) DEFAULT '',
    base_currency_id BIGINT NOT NULL REFERENCES organization_currency(id) ON DELETE RESTRICT,
    fiscal_year_start_month INTEGER NOT NULL DEFAULT 1 CHECK (fiscal_year_start_month BETWEEN 1 AND 12),
    logo VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS organization_branch (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) DEFAULT '',
    country VARCHAR(100) NOT NULL,
    is_headquarters BOOLEAN NOT NULL DEFAULT FALSE,
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS organization_department (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    parent_department_id BIGINT REFERENCES organization_department(id) ON DELETE SET NULL,
    manager_id BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- -----------------------------------------------------------------------------
-- 3. FINANCIAL ACCOUNTING & GENERAL LEDGER
-- -----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS accounting_account (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    code VARCHAR(20) NOT NULL,
    name VARCHAR(150) NOT NULL,
    account_type VARCHAR(20) NOT NULL,
    subtype VARCHAR(30) NOT NULL,
    currency_id BIGINT NOT NULL REFERENCES organization_currency(id) ON DELETE RESTRICT,
    balance_debit NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    balance_credit NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_company_account_code UNIQUE (company_id, code)
);
CREATE INDEX IF NOT EXISTS idx_account_type ON accounting_account(account_type);

CREATE TABLE IF NOT EXISTS accounting_journalentry (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    entry_number VARCHAR(50) NOT NULL UNIQUE,
    entry_date DATE NOT NULL,
    entry_type VARCHAR(20) NOT NULL DEFAULT 'GENERAL',
    reference_document VARCHAR(100) DEFAULT '',
    narration TEXT DEFAULT '',
    is_posted BOOLEAN NOT NULL DEFAULT FALSE,
    is_balanced BOOLEAN NOT NULL DEFAULT TRUE,
    total_debit NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    total_credit NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    created_by_id BIGINT REFERENCES accounts_user(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_journal_date ON accounting_journalentry(entry_date);
CREATE INDEX IF NOT EXISTS idx_journal_posted ON accounting_journalentry(is_posted);

CREATE TABLE IF NOT EXISTS accounting_journalentryline (
    id BIGSERIAL PRIMARY KEY,
    journal_entry_id BIGINT NOT NULL REFERENCES accounting_journalentry(id) ON DELETE CASCADE,
    account_id BIGINT NOT NULL REFERENCES accounting_account(id) ON DELETE RESTRICT,
    debit_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (debit_amount >= 0.00),
    credit_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (credit_amount >= 0.00),
    description VARCHAR(255) DEFAULT '',
    partner_name VARCHAR(150) DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_journal_lines_acc ON accounting_journalentryline(account_id);

-- -----------------------------------------------------------------------------
-- 4. PRODUCTS & MULTI-WAREHOUSE INVENTORY
-- -----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS products_productcategory (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(30) NOT NULL UNIQUE,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS products_unitofmeasure (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,
    symbol VARCHAR(10) NOT NULL
);

CREATE TABLE IF NOT EXISTS products_product (
    id BIGSERIAL PRIMARY KEY,
    sku VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    category_id BIGINT REFERENCES products_productcategory(id) ON DELETE SET NULL,
    uom_id BIGINT REFERENCES products_unitofmeasure(id) ON DELETE RESTRICT,
    cost_price NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (cost_price >= 0.00),
    selling_price NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (selling_price >= 0.00),
    barcode VARCHAR(50),
    brand VARCHAR(100) DEFAULT '',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_product_sku ON products_product(sku);
CREATE INDEX IF NOT EXISTS idx_product_barcode ON products_product(barcode);

CREATE TABLE IF NOT EXISTS inventory_warehouse (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    branch_id BIGINT NOT NULL REFERENCES organization_branch(id) ON DELETE CASCADE,
    code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inventory_stocklevel (
    id BIGSERIAL PRIMARY KEY,
    warehouse_id BIGINT NOT NULL REFERENCES inventory_warehouse(id) ON DELETE CASCADE,
    product_id BIGINT NOT NULL REFERENCES products_product(id) ON DELETE CASCADE,
    quantity_on_hand NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (quantity_on_hand >= 0.00),
    quantity_reserved NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (quantity_reserved >= 0.00),
    reorder_point NUMERIC(12, 2) NOT NULL DEFAULT 10.00,
    reorder_quantity NUMERIC(12, 2) NOT NULL DEFAULT 50.00,
    CONSTRAINT uq_wh_product UNIQUE (warehouse_id, product_id)
);

CREATE TABLE IF NOT EXISTS inventory_stockvaluationlayer (
    id BIGSERIAL PRIMARY KEY,
    stock_level_id BIGINT NOT NULL REFERENCES inventory_stocklevel(id) ON DELETE CASCADE,
    batch_number VARCHAR(50) NOT NULL,
    initial_quantity NUMERIC(12, 2) NOT NULL,
    remaining_quantity NUMERIC(12, 2) NOT NULL CHECK (remaining_quantity >= 0.00),
    unit_cost NUMERIC(12, 2) NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expiration_date DATE
);
CREATE INDEX IF NOT EXISTS idx_fifo_layers ON inventory_stockvaluationlayer(stock_level_id, received_at ASC) WHERE remaining_quantity > 0.00;

COMMIT;
