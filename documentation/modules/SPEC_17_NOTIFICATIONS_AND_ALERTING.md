# Technical Specification: Real-Time Notifications & Alerting (App 17)

## 1. Module Overview
The Notifications subsystem (`apps.notifications`) delivers real-time in-app alerts, unread counter badges, priority indicators, and event notifications (e.g. Purchase Order approvals, low inventory warnings, SLA breach escalations).

---

## 2. Data Models & Entity Schemas

### 2.1. `Notification`
- `recipient` (ForeignKey): User receiving the alert.
- `title`, `message` (CharField / TextField).
- `notification_type`: `SYSTEM`, `TASK`, `APPROVAL`, `WARNING`, `INFO`.
- `is_read` (BooleanField): Read/unread state.
- `action_url` (CharField): Direct clickable navigation link.
- `created_at` (DateTimeField): Auto timestamp.

---

## 3. UI Integration & Real-Time Polling
- Integrated directly into the top global navigation bar bell icon.
- Features one-click **"Mark All as Read"** and asynchronous polling endpoint (`/notifications/unread-count/`).
