# Integration Specification: Salesforce CRM Bidirectional Synchronization

## 1. Executive Summary
This document specifies the bidirectional synchronization architecture connecting Salesforce CRM Enterprise with Nexus ERP.

```
+-------------------+        REST API v1 / Webhooks        +-------------------+
|  Salesforce CRM   | <==============================> |     Nexus ERP     |
|  * Lead / Account |        OAuth 2.0 Mutual TLS      |  * CRM Customers  |
|  * Opportunity    |                                  |  * Sales Orders   |
|  * Price Book     |                                  |  * Tax Invoices   |
+-------------------+                                  +-------------------+
```

---

## 2. Entity Mapping & Data Schema

| Salesforce Object | Nexus ERP Target Model | Sync Direction | Trigger Event |
| :--- | :--- | :--- | :--- |
| `Lead` | `crm.Lead` | Inbound &rarr; ERP | On Lead Created in Web-to-Lead |
| `Account` | `crm.Customer` | Bidirectional | On Account Update / Creation |
| `Opportunity (Closed Won)` | `sales.SalesOrder` | Inbound &rarr; ERP | On Opportunity Stage = Closed/Won |
| `Product2` | `products.Product` | Outbound &rarr; SFDC | On Product SKU Created in ERP |
| `Invoice__c` | `sales.CustomerInvoice` | Outbound &rarr; SFDC | On Tax Invoice Finalized |

---

## 3. Webhook Delivery & Idempotency
- Incoming payloads verify Salesforce OAuth2 Bearer token in the `Authorization` header.
- Idempotency key stored in Redis (`sfdc_event_<UUID>`) with a 24-hour TTL to prevent duplicate order generation.
