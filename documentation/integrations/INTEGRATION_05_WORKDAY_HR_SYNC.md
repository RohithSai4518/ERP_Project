# Integration Specification: Workday Human Capital Management Sync

## 1. Executive Summary
This document specifies the Enterprise Service Bus (ESB) integration between Workday HCM and Nexus ERP for master employee profiles, supervisory hierarchy, and job compensation bands.

---

## 2. Synchronization Pipeline
- **Employee Master**: Inbound RaaS (Report-as-a-Service) XML/JSON extract synchronized nightly.
- **New Hires**: Automated profile generation in `apps.employees`.
- **Terminations**: Automatically triggers `is_active = False` in `apps.accounts.models.User` and disables 2FA credentials.
