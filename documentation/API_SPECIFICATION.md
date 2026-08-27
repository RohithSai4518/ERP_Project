# Nexus ERP - REST API & Webhook Technical Specification

The Nexus ERP platform exposes a comprehensive, versioned RESTful API mounted on `/api/v1/` for programmatic interaction, third-party integrations, mobile clients, and enterprise microservices.

---

## 1. Authentication & API Headers

### 1.1. Authentication Mechanisms
The API supports two authentication schemes:
1. **Session Authentication**: Active browser session cookie authentication (default for web frontend).
2. **Bearer Token Authentication**: Standard API tokens or JWT passed in the HTTP Authorization header:
   ```http
   Authorization: Bearer <your_api_token_here>
   ```

### 1.2. Standard Request & Response Headers
- **`Accept: application/json`**: Required on all requests.
- **`Content-Type: application/json`**: Required on all `POST`, `PUT`, `PATCH` requests.
- **`X-Nexus-Request-ID`**: Unique UUID tracking the request across audit logs.

---

## 2. API Endpoints Reference

### 2.1. Products & Inventory API

#### `GET /api/v1/products/`
Retrieves a paginated list of catalog products.
- **Query Parameters**:
  - `q` (string): Search SKU, product name, or barcode.
  - `category` (integer): Filter by Category ID.
  - `status` (string): `active` or `archived`.
- **Response (200 OK)**:
  ```json
  [
    {
      "id": 1,
      "sku": "SKU-SRV-R750",
      "name": "PowerEdge R750 2U Rack Server",
      "cost_price": "4200.00",
      "selling_price": "6800.00",
      "barcode": "0123456789012",
      "status": "active"
    }
  ]
  ```

#### `GET /api/v1/stock-levels/`
Inquires real-time inventory balances across warehouses.
- **Response (200 OK)**:
  ```json
  [
    {
      "id": 1,
      "product_sku": "SKU-SRV-R750",
      "warehouse_name": "East Coast Central Fulfillment Hub",
      "quantity_on_hand": "15.00",
      "quantity_reserved": "2.00",
      "quantity_available": "13.00",
      "reorder_point": "5.00"
    }
  ]
  ```

---

### 2.2. CRM & Sales Orders API

#### `GET /api/v1/customers/`
Retrieves customer master accounts.
- **Response (200 OK)**:
  ```json
  [
    {
      "id": 1,
      "customer_code": "CUST-1001",
      "name": "Acme Global Aerospace Inc.",
      "email": "defense.procure@acme-aero.internal",
      "credit_limit": "250000.00",
      "payment_terms_days": 30,
      "is_active": true
    }
  ]
  ```

#### `GET /api/v1/sales-orders/`
Lists customer sales orders.
- **Response (200 OK)**:
  ```json
  [
    {
      "id": 1,
      "so_number": "SO-2026-0001",
      "customer_name": "Acme Global Aerospace Inc.",
      "order_date": "2026-07-05",
      "total_amount": "29614.00",
      "status": "invoiced"
    }
  ]
  ```

---

### 2.3. Financial Accounting & Invoices API

#### `GET /api/v1/accounts/`
Inquires the Master Chart of Accounts (COA).
- **Response (200 OK)**:
  ```json
  [
    {
      "id": 1,
      "code": "1010",
      "name": "Operating Cash Vault",
      "account_type": "ASSET",
      "subtype": "CASH_BANK",
      "net_balance": "50000.00"
    }
  ]
  ```

#### `GET /api/v1/invoices/`
Inquires customer invoices and receivable statuses.
- **Response (200 OK)**:
  ```json
  [
    {
      "id": 1,
      "invoice_number": "INV-2026-0001",
      "customer_name": "Acme Global Aerospace Inc.",
      "invoice_date": "2026-07-06",
      "due_date": "2026-08-05",
      "total_amount": "29614.00",
      "paid_amount": "29614.00",
      "balance_due": "0.00",
      "status": "paid"
    }
  ]
  ```

---

## 3. Outbound Webhook Event Notifications

Nexus ERP publishes real-time webhook event notifications upon business domain lifecycle state transitions:

### 3.1. Supported Webhook Events
- `sales_order.created`: Triggered when a new sales order is entered.
- `sales_order.fulfilled`: Triggered when goods are dispatched from the warehouse.
- `customer_invoice.paid`: Triggered when an invoice is fully settled.
- `purchase_order.received`: Triggered upon Goods Receipt Note (GRN) posting.
- `inventory.low_stock`: Triggered when a stock level drops below its reorder point.
- `support_ticket.sla_breached`: Triggered when an SLA deadline is exceeded.

### 3.2. Webhook Signature Verification
Every outbound HTTP POST payload contains an HMAC-SHA256 signature in the `X-Nexus-Signature` header:
```python
import hmac
import hashlib

def verify_nexus_webhook(secret_key: str, payload_bytes: bytes, received_signature: str) -> bool:
    expected = "sha256=" + hmac.new(
        secret_key.encode('utf-8'),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, received_signature)
```
