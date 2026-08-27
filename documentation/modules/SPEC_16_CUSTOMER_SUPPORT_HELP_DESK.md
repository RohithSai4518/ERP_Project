# Technical Specification: Customer Support Helpdesk & SLA Engine (App 16)

## 1. Module Overview
The Support subsystem (`apps.support`) manages customer ticket lifecycles, threaded communication messages, business-hours Service Level Agreement (SLA) timers, automated risk escalation, and self-service Knowledge Base article recommendations.

---

## 2. Data Models & Entity Schemas

### 2.1. `SupportTicket`
- `ticket_number` (CharField, Unique): Ticket ID (e.g. `TCK-2026-0001`).
- `customer` (ForeignKey): Impacted client.
- `assigned_to` (ForeignKey): Support engineer.
- `priority`: `LOW`, `MEDIUM`, `HIGH`, `URGENT`.
- `status`: `OPEN`, `IN_PROGRESS`, `WAITING_CUSTOMER`, `RESOLVED`, `CLOSED`.
- `sla_due_at` (DateTimeField): Target resolution deadline.

### 2.2. `TicketMessage`
- `sender` (ForeignKey): User author.
- `message_body` (TextField).
- `is_internal_note` (BooleanField): Private internal staff memo flag.

---

## 3. Mathematical & Algorithmic Engines

### 3.1. Business-Hours SLA Calculator
Calculates deadlines by advancing exclusively through defined operating hours (8:00 AM to 6:00 PM, Monday through Friday), skipping non-operating hours and weekends.

### 3.2. SLA Breach Health Classifier
- `HEALTHY`: Time remaining $> 3$ hours.
- `WARNING`: Time remaining between 1 and 3 hours.
- `CRITICAL_RISK`: Time remaining $< 60$ minutes.
- `BREACHED`: Current time exceeds `sla_due_at`.
