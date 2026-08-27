# Nexus ERP - Enterprise Systems Integration & EDI Manual

This technical manual specifies the protocols, electronic data interchange (EDI) formats, banking messaging standards, and webhook architectures for integrating Nexus ERP with external enterprise ecosystems.

---

## 1. Electronic Data Interchange (EDI) for Supply Chain

Nexus ERP interfaces with global supply chain trading partners (distributors, 3PL warehouses, freight forwarders, retail giants) via ANSI ASC X12 and UN/EDIFACT standard electronic transaction sets.

### 1.1. Core Supported EDI Transaction Sets
- **EDI 850 (Purchase Order)**: Inbound/Outbound purchase orders transmitted between buyers and suppliers.
- **EDI 855 (Purchase Order Acknowledgment)**: Vendor acceptance, delivery date confirmation, or item backorders.
- **EDI 856 (Advance Ship Notice / ASN)**: Comprehensive carton-level packing slip detailing tracking barcodes and SSCC-18 pallet numbers before shipment arrival.
- **EDI 810 (Commercial Invoice)**: Electronic tax invoice for 3-way matching and Accounts Payable settlement.
- **EDI 846 (Inventory Inquiry / Advice)**: Real-time stock level synchronization between 3PL warehouses and Nexus ERP.

### 1.2. ANSI X12 EDI 850 Segment Mapping Example
```edi
ISA*00*          *00*          *ZZ*NEXUSERP       *ZZ*SUPPLIERGLOBAL *260827*1000*U*00401*000000101*0*P*>~
GS*PO*NEXUSERP*SUPPLIERGLOBAL*20260827*1000*101*X*004010~
ST*850*0001~
BEG*00*SA*PO-2026-0001**20260827~
CUR*BY*USD~
N1*BY*Nexus Enterprise Corp*92*BR-01~
N1*SE*Apex Precision OEM*92*VEND-1001~
PO1*1*10*EA*4200.00**VN*SKU-SRV-R750~
PID*F****PowerEdge R750 2U Rack Server~
CTT*1*10~
SE*9*0001~
GE*1*101~
IEA*1*000000101~
```

---

## 2. Banking & Financial Messaging (ISO 20022 & SWIFT MT940)

Nexus ERP interfaces directly with Tier-1 corporate treasury banks (JPMorgan Chase, Bank of America, HSBC, Citibank, BNP Paribas) for electronic disbursements and automated bank statement clearing.

### 2.1. Inbound Bank Statement Feeds: SWIFT MT940
Daily end-of-day electronic statements are imported and parsed into `apps.accounting.bank_reconciliation`:
- **`:20:` Transaction Reference Number**: Bank batch unique ID.
- **`:25:` Account Identification**: International Bank Account Number (IBAN).
- **`:28C:` Statement Sequence Number**: Daily sequential statement sheet counter.
- **`:60F:` Opening Balance**: Currency, date, and opening cleared balance.
- **`:61:` Statement Line Items**: Value date, entry date, debit/credit mark, transaction amount, and bank transaction code (NTRF = Wire Transfer, NCHK = Check, NMSC = Service Fee).
- **`:86:` Information to Account Owner**: Detailed counterparty name and remittance memo.
- **`:62F:` Closing Available Balance**: End-of-day verified bank balance.

### 2.2. Outbound Salary & Vendor Disbursements: NACHA & ISO 20022 `pain.001`
- **US Domestic ACH**: Formatted as 94-character fixed-width NACHA files (`apps.payroll.direct_deposit_nacha`).
- **SEPA & International Corporate Payments**: Formatted as ISO 20022 XML `pain.001.001.03` Credit Transfer Initiation messages.

---

## 3. Asynchronous Outbound Webhooks & Microservices

### 3.1. Webhook Lifecycle
```
[ ERP Database Mutation ]
         │
         ▼
[ WebhookDispatcher Service ]
         │
         ├─► Serializes Standard JSON Envelope
         ├─► Computes HMAC-SHA256 Signature
         └─► Dispatches HTTP POST to Registered Endpoint
```

### 3.2. Idempotency & Exponential Backoff Retries
If the remote microservice responds with a non-2xx status code or network timeout:
- **Attempt 1**: Immediate execution.
- **Attempt 2**: Retry after 10 seconds.
- **Attempt 3**: Retry after 60 seconds.
- **Attempt 4**: Retry after 5 minutes.
- **Attempt 5 (Final)**: Retry after 30 minutes; if still failing, dead-letter alert is routed to DevOps support.
