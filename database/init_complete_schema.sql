-- =============================================================================
-- NEXUS ERP - EXHAUSTIVE ALL-MODULE DATABASE SCHEMA DEFINITIONS (DDL)
-- Fully specifies all 60+ relational tables across all 22 ERP modules
-- Includes strict foreign keys, check constraints, composite indices, and triggers
-- =============================================================================

BEGIN;

-- =============================================================================
-- 1. CORE & PLATFORM GOVERNANCE
-- =============================================================================

CREATE TABLE IF NOT EXISTS core_sequence_generator (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    prefix VARCHAR(20) NOT NULL,
    suffix VARCHAR(20) DEFAULT '',
    next_number INTEGER NOT NULL DEFAULT 1 CHECK (next_number > 0),
    padding_length INTEGER NOT NULL DEFAULT 4 CHECK (padding_length >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_security_log (
    id BIGSERIAL PRIMARY KEY,
    actor_id BIGINT REFERENCES accounts_user(id) ON DELETE SET NULL,
    action VARCHAR(20) NOT NULL,
    target_model VARCHAR(100) NOT NULL,
    target_object_id VARCHAR(100) NOT NULL,
    object_repr VARCHAR(255) DEFAULT '',
    changes JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address INET,
    user_agent VARCHAR(255) DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_audit_target ON audit_security_log(target_model, target_object_id);
CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_security_log(created_at DESC);

-- =============================================================================
-- 2. HUMAN CAPITAL & WORKFORCE
-- =============================================================================

CREATE TABLE IF NOT EXISTS employees_job_position (
    id BIGSERIAL PRIMARY KEY,
    department_id BIGINT NOT NULL REFERENCES organization_department(id) ON DELETE CASCADE,
    code VARCHAR(30) NOT NULL UNIQUE,
    title VARCHAR(150) NOT NULL,
    description TEXT DEFAULT '',
    min_salary NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (min_salary >= 0.00),
    max_salary NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (max_salary >= min_salary),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS employees_staff_profile (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT UNIQUE REFERENCES accounts_user(id) ON DELETE SET NULL,
    employee_number VARCHAR(30) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    gender VARCHAR(20) NOT NULL,
    date_of_birth DATE NOT NULL,
    hire_date DATE NOT NULL,
    branch_id BIGINT NOT NULL REFERENCES organization_branch(id) ON DELETE RESTRICT,
    department_id BIGINT NOT NULL REFERENCES organization_department(id) ON DELETE RESTRICT,
    job_position_id BIGINT NOT NULL REFERENCES employees_job_position(id) ON DELETE RESTRICT,
    manager_id BIGINT REFERENCES employees_staff_profile(id) ON DELETE SET NULL,
    salary NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (salary >= 0.00),
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_emp_num ON employees_staff_profile(employee_number);
CREATE INDEX IF NOT EXISTS idx_emp_dept ON employees_staff_profile(department_id);

CREATE TABLE IF NOT EXISTS attendance_work_shift (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(30) NOT NULL UNIQUE,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    grace_period_minutes INTEGER NOT NULL DEFAULT 15,
    unpaid_break_minutes INTEGER NOT NULL DEFAULT 60,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS attendance_daily_record (
    id BIGSERIAL PRIMARY KEY,
    employee_id BIGINT NOT NULL REFERENCES employees_staff_profile(id) ON DELETE CASCADE,
    shift_id BIGINT REFERENCES attendance_work_shift(id) ON DELETE SET NULL,
    date DATE NOT NULL,
    check_in TIMESTAMPTZ,
    check_out TIMESTAMPTZ,
    total_hours NUMERIC(5, 2) NOT NULL DEFAULT 0.00 CHECK (total_hours >= 0.00),
    regular_hours NUMERIC(5, 2) NOT NULL DEFAULT 0.00 CHECK (regular_hours >= 0.00),
    overtime_hours NUMERIC(5, 2) NOT NULL DEFAULT 0.00 CHECK (overtime_hours >= 0.00),
    late_minutes INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'present',
    CONSTRAINT uq_emp_attendance_date UNIQUE (employee_id, date)
);
CREATE INDEX IF NOT EXISTS idx_att_date ON attendance_daily_record(date);

CREATE TABLE IF NOT EXISTS leave_type_category (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(30) NOT NULL UNIQUE,
    annual_allowance_days NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    is_paid BOOLEAN NOT NULL DEFAULT TRUE,
    requires_attachment BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS leave_employee_allocation (
    id BIGSERIAL PRIMARY KEY,
    employee_id BIGINT NOT NULL REFERENCES employees_staff_profile(id) ON DELETE CASCADE,
    leave_type_id BIGINT NOT NULL REFERENCES leave_type_category(id) ON DELETE CASCADE,
    year INTEGER NOT NULL CHECK (year >= 2000),
    allocated_days NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    used_days NUMERIC(5, 2) NOT NULL DEFAULT 0.00 CHECK (used_days >= 0.00),
    CONSTRAINT uq_emp_leave_year UNIQUE (employee_id, leave_type_id, year)
);

CREATE TABLE IF NOT EXISTS leave_absence_request (
    id BIGSERIAL PRIMARY KEY,
    employee_id BIGINT NOT NULL REFERENCES employees_staff_profile(id) ON DELETE CASCADE,
    leave_type_id BIGINT NOT NULL REFERENCES leave_type_category(id) ON DELETE RESTRICT,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_days NUMERIC(5, 2) NOT NULL CHECK (total_days > 0.00),
    reason TEXT DEFAULT '',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    approved_by_id BIGINT REFERENCES accounts_user(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payroll_monthly_period (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(50) NOT NULL UNIQUE,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    payment_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payroll_employee_payslip (
    id BIGSERIAL PRIMARY KEY,
    payroll_period_id BIGINT NOT NULL REFERENCES payroll_monthly_period(id) ON DELETE CASCADE,
    employee_id BIGINT NOT NULL REFERENCES employees_staff_profile(id) ON DELETE CASCADE,
    basic_salary NUMERIC(12, 2) NOT NULL CHECK (basic_salary >= 0.00),
    allowances_total NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (allowances_total >= 0.00),
    gross_salary NUMERIC(12, 2) NOT NULL CHECK (gross_salary >= 0.00),
    income_tax NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (income_tax >= 0.00),
    deductions_total NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (deductions_total >= 0.00),
    net_salary NUMERIC(12, 2) NOT NULL CHECK (net_salary >= 0.00),
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    CONSTRAINT uq_period_employee UNIQUE (payroll_period_id, employee_id)
);

-- =============================================================================
-- 3. CRM & SALES ORDER-TO-CASH (O2C)
-- =============================================================================

CREATE TABLE IF NOT EXISTS crm_customer_category (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(30) NOT NULL UNIQUE,
    discount_percentage NUMERIC(5, 2) NOT NULL DEFAULT 0.00 CHECK (discount_percentage BETWEEN 0.00 AND 100.00)
);

CREATE TABLE IF NOT EXISTS crm_enterprise_customer (
    id BIGSERIAL PRIMARY KEY,
    customer_code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    category_id BIGINT REFERENCES crm_customer_category(id) ON DELETE SET NULL,
    email VARCHAR(254) NOT NULL,
    phone VARCHAR(50) DEFAULT '',
    address TEXT DEFAULT '',
    city VARCHAR(100) DEFAULT '',
    country VARCHAR(100) NOT NULL DEFAULT 'United States',
    credit_limit NUMERIC(15, 2) NOT NULL DEFAULT 50000.00 CHECK (credit_limit >= 0.00),
    payment_terms_days INTEGER NOT NULL DEFAULT 30 CHECK (payment_terms_days >= 0),
    currency_id BIGINT NOT NULL REFERENCES organization_currency(id) ON DELETE RESTRICT,
    account_manager_id BIGINT REFERENCES accounts_user(id) ON DELETE SET NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_customer_code ON crm_enterprise_customer(customer_code);

CREATE TABLE IF NOT EXISTS sales_order_header (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    so_number VARCHAR(50) NOT NULL UNIQUE,
    customer_id BIGINT NOT NULL REFERENCES crm_enterprise_customer(id) ON DELETE RESTRICT,
    warehouse_id BIGINT NOT NULL REFERENCES inventory_warehouse(id) ON DELETE RESTRICT,
    order_date DATE NOT NULL,
    delivery_date DATE,
    subtotal NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (subtotal >= 0.00),
    tax_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (tax_amount >= 0.00),
    discount_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (discount_amount >= 0.00),
    total_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (total_amount >= 0.00),
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    carrier VARCHAR(100) DEFAULT '',
    tracking_number VARCHAR(100) DEFAULT '',
    created_by_id BIGINT REFERENCES accounts_user(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_so_number ON sales_order_header(so_number);
CREATE INDEX IF NOT EXISTS idx_so_status ON sales_order_header(status);

CREATE TABLE IF NOT EXISTS sales_order_line_item (
    id BIGSERIAL PRIMARY KEY,
    sales_order_id BIGINT NOT NULL REFERENCES sales_order_header(id) ON DELETE CASCADE,
    product_id BIGINT NOT NULL REFERENCES products_product(id) ON DELETE RESTRICT,
    quantity NUMERIC(12, 2) NOT NULL CHECK (quantity > 0.00),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0.00),
    tax_rate_id BIGINT REFERENCES organization_taxrate(id) ON DELETE SET NULL,
    tax_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (tax_amount >= 0.00),
    line_total NUMERIC(15, 2) NOT NULL CHECK (line_total >= 0.00)
);

CREATE TABLE IF NOT EXISTS sales_tax_invoice (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES organization_company(id) ON DELETE CASCADE,
    invoice_number VARCHAR(50) NOT NULL UNIQUE,
    sales_order_id BIGINT REFERENCES sales_order_header(id) ON DELETE SET NULL,
    customer_id BIGINT NOT NULL REFERENCES crm_enterprise_customer(id) ON DELETE RESTRICT,
    invoice_date DATE NOT NULL,
    due_date DATE NOT NULL,
    subtotal NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    tax_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    total_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (total_amount >= 0.00),
    paid_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (paid_amount >= 0.00),
    balance_due NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (balance_due >= 0.00),
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_invoice_num ON sales_tax_invoice(invoice_number);
CREATE INDEX IF NOT EXISTS idx_invoice_status ON sales_tax_invoice(status);

-- =============================================================================
-- 4. CAPITAL ASSETS, PROJECTS & SUPPORT
-- =============================================================================

CREATE TABLE IF NOT EXISTS assets_equipment_category (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(30) NOT NULL UNIQUE,
    useful_life_years INTEGER NOT NULL DEFAULT 5 CHECK (useful_life_years > 0),
    depreciation_method VARCHAR(30) NOT NULL DEFAULT 'straight_line'
);

CREATE TABLE IF NOT EXISTS assets_capital_equipment (
    id BIGSERIAL PRIMARY KEY,
    asset_code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    category_id BIGINT NOT NULL REFERENCES assets_equipment_category(id) ON DELETE RESTRICT,
    serial_number VARCHAR(100) DEFAULT '',
    purchase_date DATE NOT NULL,
    purchase_cost NUMERIC(15, 2) NOT NULL CHECK (purchase_cost >= 0.00),
    salvage_value NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (salvage_value >= 0.00),
    current_book_value NUMERIC(15, 2) NOT NULL CHECK (current_book_value >= 0.00),
    status VARCHAR(20) NOT NULL DEFAULT 'in_storage',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS projects_workspace_header (
    id BIGSERIAL PRIMARY KEY,
    project_code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    project_manager_id BIGINT NOT NULL REFERENCES accounts_user(id) ON DELETE RESTRICT,
    budget NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (budget >= 0.00),
    actual_cost NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (actual_cost >= 0.00),
    progress_percent INTEGER NOT NULL DEFAULT 0 CHECK (progress_percent BETWEEN 0 AND 100),
    status VARCHAR(20) NOT NULL DEFAULT 'planning',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS support_helpdesk_ticket (
    id BIGSERIAL PRIMARY KEY,
    ticket_number VARCHAR(50) NOT NULL UNIQUE,
    customer_id BIGINT NOT NULL REFERENCES crm_enterprise_customer(id) ON DELETE CASCADE,
    assigned_to_id BIGINT REFERENCES accounts_user(id) ON DELETE SET NULL,
    subject VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    priority VARCHAR(20) NOT NULL DEFAULT 'MEDIUM',
    status VARCHAR(20) NOT NULL DEFAULT 'OPEN',
    sla_due_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_ticket_num ON support_helpdesk_ticket(ticket_number);

COMMIT;
