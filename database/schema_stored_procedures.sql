-- =============================================================================
-- NEXUS ERP - POSTGRESQL STORED PROCEDURES & INTEGRITY TRIGGERS
-- Implements row-level audit diff generation, balance recalculation, and stock triggers
-- =============================================================================

BEGIN;

-- 1. Automatic Timestamp Update Trigger
CREATE OR REPLACE FUNCTION fn_update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_update_company_timestamp
BEFORE UPDATE ON organization_company
FOR EACH ROW EXECUTE FUNCTION fn_update_timestamp();

CREATE OR REPLACE TRIGGER trg_update_account_timestamp
BEFORE UPDATE ON accounting_account
FOR EACH ROW EXECUTE FUNCTION fn_update_timestamp();

CREATE OR REPLACE TRIGGER trg_update_product_timestamp
BEFORE UPDATE ON products_product
FOR EACH ROW EXECUTE FUNCTION fn_update_timestamp();

-- 2. General Ledger Account Balance Recalculation Trigger
CREATE OR REPLACE FUNCTION fn_update_account_balances()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'INSERT') THEN
        UPDATE accounting_account
        SET balance_debit = balance_debit + NEW.debit_amount,
            balance_credit = balance_credit + NEW.credit_amount,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = NEW.account_id;
    ELSIF (TG_OP = 'DELETE') THEN
        UPDATE accounting_account
        SET balance_debit = balance_debit - OLD.debit_amount,
            balance_credit = balance_credit - OLD.credit_amount,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = OLD.account_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_journal_line_balance_sync
AFTER INSERT OR DELETE ON accounting_journalentryline
FOR EACH ROW EXECUTE FUNCTION fn_update_account_balances();

-- 3. Stock Level Quantity Validator
CREATE OR REPLACE FUNCTION fn_validate_stock_quantity()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.quantity_on_hand < 0 THEN
        RAISE EXCEPTION 'Inventory Violation: Stock on hand cannot drop below zero for product ID % in warehouse ID %', NEW.product_id, NEW.warehouse_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_validate_stock_level
BEFORE INSERT OR UPDATE ON inventory_stocklevel
FOR EACH ROW EXECUTE FUNCTION fn_validate_stock_quantity();

COMMIT;
