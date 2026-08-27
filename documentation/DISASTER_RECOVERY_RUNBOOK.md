# Nexus ERP - Disaster Recovery & Business Continuity Runbook

## 1. Executive Disaster Recovery Objectives

Nexus ERP maintains strict service availability and data protection targets across mission-critical enterprise environments:

- **Recovery Point Objective (RPO)**: **$< 5$ minutes** (Maximum allowable data loss during an catastrophic datacenter outage).
- **Recovery Time Objective (RTO)**: **$< 30$ minutes** (Target time to restore complete operational functionality in a secondary failover region).
- **Availability SLA**: **99.95% Annual Uptime** ($\le 4.38$ hours of cumulative unscheduled downtime per calendar year).

```
+-----------------------------------------------------------------------------------+
|                  PRIMARY REGION                    DISASTER RECOVERY REGION       |
|                 (e.g. us-east-1)                       (e.g. us-west-2)           |
+-----------------------------------------------------------------------------------+
|                                                                                   |
|  [ Web Application Nodes ]                                                        |
|  * Gunicorn / Django (Active)                                                     |
|            │                                                                      |
|            ▼ (Synchronous Write)                                                  |
|  ┌──────────────────┐    Streaming Replication (WAL)    ┌──────────────────┐      |
|  │ PostgreSQL 16    ├──────────────────────────────────►│ PostgreSQL 16    │      |
|  │ Primary (Read/W) │                                   │ Standby (Hot RO) │      |
|  └─────────┬────────┘                                   └──────────────────┘      |
|            │ (Continuous WAL Archiving)                           ▲               |
|            ▼                                                      │               |
|  ┌──────────────────┐    Cross-Region S3 Sync           ┌─────────┴────────┐      |
|  │ S3 WAL Vault     ├──────────────────────────────────►│ S3 WAL Replica   │      |
|  └──────────────────┘                                   └──────────────────┘      |
|                                                                                   |
+-----------------------------------------------------------------------------------+
```

---

## 2. Backup Schedules & Retention Policy

### 2.1. Backup Cadence
1. **Continuous Write-Ahead Log (WAL) Archiving**: PostgreSQL WAL segments are compressed and shipped to offsite cloud storage every 60 seconds (enables Point-in-Time Recovery / PITR to any second within 30 days).
2. **Daily Full Physical Snapshot**: Automated consistent pg_dump / LVM volume snapshot taken at 02:00 UTC daily.
3. **Weekly Long-Term Snapshot**: Retained for 52 weeks in write-once-read-many (WORM) storage.
4. **Annual Fiscal Year-End Snapshot**: Immutable archive retained for 7 years to satisfy statutory tax compliance requirements.

---

## 3. Emergency Failover Runbook (Step-by-Step)

When a critical datacenter outage or catastrophic hardware failure occurs in the Primary Availability Zone:

### Phase 1: Incident Assessment & Triage (T + 0 to 5 Minutes)
1. Duty Incident Commander confirms primary cluster is unresponsive.
2. Confirm standby database replica is healthy and verify WAL replication lag:
   ```sql
   SELECT pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn(), 
          pg_last_xact_replay_timestamp();
   ```

### Phase 2: Database Standby Promotion (T + 5 to 10 Minutes)
1. Promote the secondary PostgreSQL standby instance to primary write master:
   ```bash
   pg_ctl promote -D /var/lib/postgresql/16/main
   ```
2. Verify promoted instance is accepting read/write transactions:
   ```sql
   SELECT pg_is_in_recovery(); -- Must return FALSE
   ```

### Phase 3: Application & Traffic Switchover (T + 10 to 20 Minutes)
1. Update DNS routing records (Route53 / Cloudflare) to point `erp.nexus-corp.com` to DR load balancer VIP.
2. Start standby Gunicorn application servers connected to promoted database.
3. Verify application health check endpoint returns `200 OK`:
   ```bash
   curl -I https://erp.nexus-corp.com/api/v1/health/
   ```

### Phase 4: Post-Failover Validation (T + 20 to 30 Minutes)
1. Perform automated synthetic transaction test (create test draft invoice, verify double-entry journal balance).
2. Notify executive stakeholders and open operations status page update.
