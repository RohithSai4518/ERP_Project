# Integration Specification: Carrier Logistics (FedEx, UPS, DHL & Freight LTL)

## 1. Executive Summary
This document specifies the multi-carrier shipping API integration for rate shopping, electronic airway bill (AWB) generation, and real-time package delivery tracking.

---

## 2. API Flow & Carrier Services

### 2.1. Rate Shopping & Carrier Selection
During sales order packing:
1. Warehouse dispatch clerk queries `/api/v1/integrations/shipping/rates/`.
2. System requests live quotes across FedEx Ground, UPS 2nd Day Air, DHL Express, and Freight LTL based on carton dimensions and total weight.
3. Selects optimal carrier balancing cost and customer delivery SLA.

### 2.2. Tracking Webhook Ingestion
1. Carrier posts tracking checkpoint events (`PICKED_UP`, `IN_TRANSIT`, `OUT_FOR_DELIVERY`, `DELIVERED`).
2. Upon `DELIVERED` milestone:
   - Updates `SalesOrder.status = 'delivered'`.
   - Dispatches confirmation notification to the customer.
