# Nexus ERP - High-Performance Database Tuning & Optimization Guide

This guide details the database indexing strategies, query optimization techniques, connection pooling architectures, and maintenance routines required to sustain sub-100ms response times on databases with millions of transaction records.

---

## 1. Indexing Strategies & Query Optimization

### 1.1. Composite B-Tree Indices
To eliminate full table scans across high-volume tables, Nexus ERP implements selective composite B-Tree indexes:

```sql
-- 1. General Ledger Fast Lookups (Company + Account + Date)
CREATE INDEX idx_gl_lines_composite 
ON accounting_journalentryline (account_id, journal_entry_id);

-- 2. Inventory Valuation FIFO Queue Traversal
CREATE INDEX idx_stock_layers_fifo 
ON inventory_stockvaluationlayer (stock_level_id, received_at ASC) 
WHERE remaining_quantity > 0;

-- 3. Customer AR Aging Inquiries
CREATE INDEX idx_ar_invoices_aging 
ON sales_customerinvoice (customer_id, due_date, status) 
WHERE balance_due > 0;

-- 4. Attendance Daily Register Lookups
CREATE INDEX idx_attendance_daily 
ON attendance_attendancerecord (employee_id, date);
```

### 1.2. Resolving N+1 Query Anti-Patterns in Django ORM
All ViewSets and View Controllers enforce explicit relationship prefetching:
- **`select_related()`**: Used for single-valued Foreign Keys (`OneToOne`, `ForeignKey`) to generate SQL `INNER JOIN` operations (e.g. `Product.objects.select_related('category', 'uom')`).
- **`prefetch_related()`**: Used for multi-valued relationships (`ManyToMany`, reverse `ForeignKey`) to execute two batched SQL queries joined in Python memory (e.g. `JournalEntry.objects.prefetch_related('lines__account')`).

---

## 2. Connection Pooling & Transaction Management

### 2.1. PgBouncer Architecture
In high-concurrency enterprise deployments with hundreds of active web and worker processes, direct PostgreSQL connections can cause memory exhaustion and lock contention. PgBouncer is deployed in **Transaction Pooling** mode:

```ini
[databases]
nexus_erp_production = host=127.0.0.1 port=5432 dbname=nexus_erp_production

[pgbouncer]
listen_port = 6432
listen_addr = 127.0.0.1
auth_type = md5
auth_file = /etc/pgbouncer/userlist.txt
pool_mode = transaction
max_client_conn = 1000
default_pool_size = 30
min_pool_size = 10
reserve_pool_size = 5
max_db_connections = 50
```

---

## 3. PostgreSQL Database Engine Parameter Tuning

Recommended settings for a dedicated database server with 32 GB RAM and 8 CPU Cores:

```ini
# /etc/postgresql/16/main/postgresql.conf

# Memory Allocations
shared_buffers = 8GB                  # 25% of total system RAM
effective_cache_size = 24GB           # 75% of total system RAM
maintenance_work_mem = 2GB
work_mem = 32MB                       # Memory per sorting/hash operation

# Write-Ahead Log (WAL) & Checkpoints
wal_buffers = 16MB
min_wal_size = 2GB
max_wal_size = 16GB
checkpoint_completion_target = 0.9

# Query Planner Cost Model for NVMe SSDs
random_page_cost = 1.1                # Fast random seek on SSD
effective_io_concurrency = 200

# Background Worker Processes
max_worker_processes = 8
max_parallel_workers_per_gather = 4
max_parallel_workers = 8
max_parallel_maintenance_workers = 4
```

---

## 4. Automated Database Vacuuming & Maintenance

### 4.1. Autovacuum Optimization
High-throughput ERP tables (such as `inventory_stocklevel`, `accounting_journalentryline`, and `attendance_attendancerecord`) accumulate dead row tuples rapidly:

```ini
# Aggressive Autovacuum Tuning
autovacuum = on
autovacuum_max_workers = 4
autovacuum_naptime = 30s
autovacuum_vacuum_threshold = 50
autovacuum_vacuum_scale_factor = 0.05   # Trigger vacuum when 5% of rows mutate
autovacuum_analyze_scale_factor = 0.02  # Trigger analyze when 2% of rows mutate
```
