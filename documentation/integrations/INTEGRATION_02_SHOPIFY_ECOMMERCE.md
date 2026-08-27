# Integration Specification: Shopify Plus Multi-Storefront Synchronization

## 1. Executive Summary
This document defines the real-time order-to-cash and inventory synchronization between multiple Shopify Plus storefronts and Nexus ERP.

---

## 2. Real-Time Webhook Lifecycle

### 2.1. Inbound Order Placement (`orders/create`)
1. Customer checks out on Shopify Plus storefront.
2. Shopify dispatches HMAC-SHA256 signed `orders/create` webhook payload to `/api/v1/integrations/shopify/orders/`.
3. Nexus ERP verifies HMAC signature against `SHOPIFY_WEBHOOK_SECRET`.
4. Creates a `sales.SalesOrder` and reserves stock in `inventory.StockLevel`.

### 2.2. Outbound Inventory Level Synchronization
1. When stock changes in Nexus ERP (via Goods Receipt or Stock Transfer), the `WebhookDispatcher` sends updated inventory levels to Shopify's `inventory_levels/set.json` endpoint.

---

## 3. Financial Reconciliation
- Shopify daily payout disbursements (Gross Sales - Merchant Processing Fees - Refunds) are matched automatically using `apps.accounting.bank_reconciliation`.
