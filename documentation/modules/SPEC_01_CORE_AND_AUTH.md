# Technical Specification: Core Platform, Identity & RBAC (Apps 01)

## 1. Module Overview
The Core and Identity subsystem (`apps.core`, `apps.accounts`) provides foundational platform primitives:
- Base abstract timestamped models (`TimeStampedModel`).
- Atomic sequence number generation with row-level locks (`NumberingSequenceService`).
- User authentication, password security policies, account lockout protection, and RFC 6238 TOTP two-factor authentication.
- Fine-grained Role-Based Access Control (RBAC) and JSON-backed permission matrices.

---

## 2. Data Models & Entity Schemas

### 2.1. `SequenceGenerator`
- `code` (CharField, Unique): Sequence mnemonic code (e.g. `INV`, `SO`, `PO`, `JV`).
- `prefix` (CharField): Static or date-parameterized prefix (e.g. `INV-2026-`).
- `next_number` (IntegerField): Incremental sequence integer counter.
- `padding_length` (IntegerField): Integer zero-padding format width (default: 4 -> `0001`).

### 2.2. `User` & `Role`
- `failed_login_attempts` (IntegerField): Tracks brute-force authentication attacks.
- `is_locked_out` (BooleanField): Auto-lock flag activated after 5 failed authentication attempts.
- `lockout_until` (DateTimeField): Cooldown timer (15 minutes).

---

## 3. Business Logic & Services

### 3.1. Pessimistic Row Locking in Sequence Generation
```python
with transaction.atomic():
    seq = SequenceGenerator.objects.select_for_update().get(code=code_key)
    allocated_id = f"{seq.prefix}{str(seq.next_number).zfill(seq.padding_length)}"
    seq.next_number += 1
    seq.save(update_fields=['next_number', 'updated_at'])
```

### 3.2. Two-Factor Authentication Engine
- Implements RFC 6238 TOTP using standard Python `hmac` and `hashlib` with zero external dependencies.
- 30-second time-step counter with +/- 1 window tolerance for clock drift.
