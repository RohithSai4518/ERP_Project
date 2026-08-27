-- =============================================================================
-- NEXUS ERP - MASTER ENTERPRISE SEED DATA (DML)
-- Preloads Core Currencies, Tax Schedules, Master Accounts, and Sample Products
-- =============================================================================

BEGIN;

-- 1. Currencies
INSERT INTO organization_currency (id, code, name, symbol, exchange_rate_to_base, is_base, is_active)
VALUES 
(1, 'USD', 'US Dollar', '$', 1.000000, TRUE, TRUE),
(2, 'EUR', 'Euro', '€', 1.085000, FALSE, TRUE),
(3, 'GBP', 'British Pound', '£', 1.275000, FALSE, TRUE),
(4, 'CAD', 'Canadian Dollar', 'CA$', 0.735000, FALSE, TRUE),
(5, 'JPY', 'Japanese Yen', '¥', 0.006700, FALSE, TRUE)
ON CONFLICT (code) DO NOTHING;

-- 2. Enterprise Company
INSERT INTO organization_company (id, name, legal_name, tax_identifier, base_currency_id, fiscal_year_start_month)
VALUES
(1, 'Nexus Enterprise Technologies Inc.', 'Nexus Enterprise Technologies Incorporated', 'US-EIN-12-9988776', 1, 1)
ON CONFLICT (name) DO NOTHING;

-- 3. Office Branches
INSERT INTO organization_branch (id, company_id, code, name, city, state, country, is_headquarters, latitude, longitude)
VALUES
(1, 1, 'BR-NYC-HQ', 'Global Corporate Headquarters', 'New York', 'NY', 'United States', TRUE, 40.748817, -73.985428),
(2, 1, 'BR-SFO-ENG', 'West Coast Engineering & Cloud Campus', 'San Francisco', 'CA', 'United States', FALSE, 37.774929, -122.419416),
(3, 1, 'BR-LON-EMEA', 'European Regional Financial Hub', 'London', '', 'United Kingdom', FALSE, 51.507351, -0.127758)
ON CONFLICT (code) DO NOTHING;

-- 4. Departments
INSERT INTO organization_department (id, company_id, code, name)
VALUES
(1, 1, 'DEP-EXEC', 'Executive Leadership & Strategy'),
(2, 1, 'DEP-ENG', 'Software Engineering & Cloud Architecture'),
(3, 1, 'DEP-FIN', 'Finance, Treasury & General Ledger'),
(4, 1, 'DEP-SALES', 'Global Enterprise Sales & Accounts'),
(5, 1, 'DEP-OPS', 'Supply Chain Logistics & Warehousing'),
(6, 1, 'DEP-HR', 'People Operations & Talent Acquisition')
ON CONFLICT (code) DO NOTHING;

-- 5. Product Categories & UOMs
INSERT INTO products_productcategory (id, name, code, description)
VALUES
(1, 'Compute & Rack Servers', 'CAT-SRV', 'Dual-socket enterprise workhorse servers and GPU accelerators'),
(2, 'Datacenter Networking', 'CAT-NET', 'Core 400G spine switches, top-of-rack switches, and gateways'),
(3, 'Enterprise Software Licenses', 'CAT-SOFT', 'SaaS cloud platform licenses and support subscriptions')
ON CONFLICT (code) DO NOTHING;

INSERT INTO products_unitofmeasure (id, name, code, symbol)
VALUES
(1, 'Each', 'UOM-EA', 'ea'),
(2, 'Box of 10', 'UOM-BOX10', 'box'),
(3, 'Annual License Seat', 'UOM-LIC', 'lic')
ON CONFLICT (code) DO NOTHING;

-- 6. Master Products Catalog
INSERT INTO products_product (id, sku, name, category_id, uom_id, cost_price, selling_price, barcode, status)
VALUES
(1, 'SKU-SRV-R750', 'PowerEdge R750 2U Rack Server (2x Xeon Platinum, 512GB DDR5)', 1, 1, 8900.00, 14500.00, '0123456789101', 'active'),
(2, 'SKU-NET-SW32-400G', 'Nexus Core Spine Switch 32-Port 400GbE QSFP-DD', 2, 1, 16500.00, 28000.00, '0123456789105', 'active'),
(3, 'SKU-SFT-ERP-ULT', 'Nexus Core ERP Enterprise Annual Subscription License', 3, 3, 500.00, 15000.00, '0123456789109', 'active')
ON CONFLICT (sku) DO NOTHING;

COMMIT;
