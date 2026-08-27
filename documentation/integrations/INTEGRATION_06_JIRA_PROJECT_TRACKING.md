# Integration Specification: Jira Software Sprint & Task Synchronization

## 1. Executive Summary
This document specifies the real-time bidirectional task and sprint synchronization between Jira Software Cloud and Nexus ERP Projects (`apps.projects`).

---

## 2. Webhook Event Mapping
- `jira:issue_created` &rarr; Generates `projects.Task` in `todo` status.
- `jira:issue_updated` (Worklog logged) &rarr; Generates `projects.Timesheet` entry, updating `actual_hours` and EVM Actual Cost (AC).
- `jira:issue_resolved` &rarr; Transitions `projects.Task` to `done` status.
